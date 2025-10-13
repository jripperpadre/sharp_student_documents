# payments/views.py
import requests
import stripe
from decimal import Decimal
import json

from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.views.decorators.csrf import csrf_exempt

from documents.models import Order
from payments.models import Payment
from cloudinary.utils import cloudinary_url
import time
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from cloudinary.utils import cloudinary_url
import time

from documents.models import Order
# ---------------------------
# Stripe Setup
# ---------------------------
stripe.api_key = settings.STRIPE_SECRET_KEY


# ---------------------------
# Email Receipt Helper
# ---------------------------
def _send_payment_receipt(order, request=None):
    """Send email receipt after successful payment."""
    if not order.buyer.email:
        return

    context = {
        "order": order,
        "buyer": order.buyer,
        "document": order.document,
        "site_name": getattr(settings, "SITE_NAME", "My Site"),
        "site_url": request.build_absolute_uri("/") if request else "http://localhost:8000",
    }

    subject = f"Receipt for your purchase: {order.document.title}"
    message = render_to_string("payments/receipt_email.txt", context)

    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [order.buyer.email],
        fail_silently=False,
    )


# ---------------------------
# Checkout Page
# ---------------------------
@login_required
def checkout(request, order_id):
    order = get_object_or_404(Order, id=order_id, buyer=request.user)
    if order.status == "paid":
        messages.info(request, "This order is already paid.")
        return redirect("payments:success", order_id=order.id)
    return render(request, "payments/checkout.html", {"order": order})


# ---------------------------
# Stripe Checkout
# ---------------------------
@login_required
def stripe_checkout(request, order_id):
    order = get_object_or_404(Order, id=order_id, buyer=request.user)

    if order.status == "paid":
        messages.info(request, "Order already paid.")
        return redirect("payments:success", order_id=order.id)

    unit_amount = int(order.document.price * Decimal("100"))

    session = stripe.checkout.Session.create(
        payment_method_types=["card"],
        line_items=[{
            "price_data": {
                "currency": getattr(order, "currency", "usd"),
                "unit_amount": unit_amount,
                "product_data": {"name": order.document.title},
            },
            "quantity": 1,
        }],
        mode="payment",
        success_url=request.build_absolute_uri(
            reverse("payments:stripe_success", args=[order.id])
        ) + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=request.build_absolute_uri(
            reverse("payments:failed", args=[order.id])
        ),
        metadata={"order_id": str(order.id)},
    )

    return redirect(session.url, code=303)


@login_required
def stripe_success(request, order_id):
    """Temporary success page (webhook will finalize the payment)."""
    session_id = request.GET.get("session_id")
    order = get_object_or_404(Order, id=order_id, buyer=request.user)

    if not session_id:
        messages.error(request, "Stripe session missing.")
        return redirect("payments:failed", order_id=order.id)

    try:
        session = stripe.checkout.Session.retrieve(session_id)
        if session.payment_status == "paid":
            messages.success(request, "Payment successful. Thank you!")
            return redirect("payments:success", order_id=order.id)
    except Exception as e:
        messages.error(request, f"Stripe error: {e}")
    return redirect("payments:failed", order_id=order.id)


# ---------------------------
# Stripe Webhook
# ---------------------------
@csrf_exempt
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE")
    endpoint_secret = settings.STRIPE_WEBHOOK_SECRET

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
    except (ValueError, stripe.error.SignatureVerificationError):
        return HttpResponse(status=400)

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        _handle_stripe_checkout(session)

    return HttpResponse(status=200)


def _handle_stripe_checkout(session):
    """Update order + create Payment when Stripe confirms payment via webhook."""
    order_id = session.get("metadata", {}).get("order_id")
    if not order_id:
        return

    try:
        order = Order.objects.get(id=order_id)
        if order.status != "paid":
            order.status = "paid"
            order.stripe_payment_intent = session.get("payment_intent")
            order.amount_paid = session.get("amount_total", 0) / 100
            order.save()

            Payment.objects.update_or_create(
                order=order,
                defaults={
                    "payment_method": "stripe",
                    "transaction_id": order.stripe_payment_intent,
                    "amount": order.amount_paid,
                    "status": "success",
                },
            )

            _send_payment_receipt(order)
    except Order.DoesNotExist:
        pass


# ---------------------------
# PayPal Checkout
# ---------------------------
def _get_paypal_base():
    return "https://api-m.sandbox.paypal.com" if getattr(settings, "PAYPAL_MODE", "sandbox") == "sandbox" else "https://api-m.paypal.com"


def _paypal_get_token():
    base = _get_paypal_base()
    resp = requests.post(
        f"{base}/v1/oauth2/token",
        auth=(settings.PAYPAL_CLIENT_ID, settings.PAYPAL_CLIENT_SECRET),
        data={"grant_type": "client_credentials"},
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


@login_required
def paypal_checkout(request, order_id):
    order = get_object_or_404(Order, id=order_id, buyer=request.user)
    if order.status == "paid":
        messages.info(request, "Order already paid.")
        return redirect("payments:success", order_id=order.id)

    try:
        token = _paypal_get_token()
        base = _get_paypal_base()
        payload = {
            "intent": "CAPTURE",
            "purchase_units": [{
                "amount": {"currency_code": "USD", "value": str(order.document.price)},
                "description": order.document.title,
            }],
            "application_context": {
                "return_url": request.build_absolute_uri(reverse("payments:paypal_return", args=[order.id])),
                "cancel_url": request.build_absolute_uri(reverse("payments:failed", args=[order.id])),
            },
        }
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        resp = requests.post(f"{base}/v2/checkout/orders", json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()

        paypal_order_id = data.get("id")
        if paypal_order_id:
            order.paypal_payment_id = paypal_order_id
            order.save()

        for link in data.get("links", []):
            if link.get("rel") == "approve":
                return redirect(link.get("href"))

        messages.error(request, "Could not start PayPal flow.")
    except Exception as e:
        messages.error(request, f"PayPal error: {e}")

    return redirect("payments:failed", order_id=order.id)


@login_required
def paypal_return(request, order_id):
    order = get_object_or_404(Order, id=order_id, buyer=request.user)
    paypal_order_id = request.GET.get("token")

    if not paypal_order_id:
        messages.error(request, "PayPal token missing.")
        return redirect("payments:failed", order_id=order.id)

    try:
        token = _paypal_get_token()
        base = _get_paypal_base()
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        resp = requests.post(f"{base}/v2/checkout/orders/{paypal_order_id}/capture", headers=headers)
        resp.raise_for_status()
        data = resp.json()

        if data.get("status") == "COMPLETED":
            order.status = "paid"
            order.paypal_payment_id = paypal_order_id
            order.amount_paid = order.document.price
            order.save()

            Payment.objects.update_or_create(
                order=order,
                defaults={
                    "payment_method": "paypal",
                    "transaction_id": paypal_order_id,
                    "amount": order.amount_paid,
                    "status": "success",
                },
            )

            _send_payment_receipt(order, request)
            messages.success(request, "PayPal payment captured successfully.")
            return redirect("payments:success", order_id=order.id)
    except Exception as e:
        messages.error(request, f"PayPal capture error: {e}")

    return redirect("payments:failed", order_id=order.id)


# ---------------------------
# Payment Status Pages
# ---------------------------



@login_required
def payment_success(request, order_id):
    order = get_object_or_404(Order, id=order_id, buyer=request.user)
    document = order.document

    if not document.file:
        messages.error(request, "No file found for this document.")
        return render(request, "payments/failed.html", {"order": order})

    # ✅ Use actual Cloudinary file URL (don’t rebuild manually)
    download_url = document.file.url

    # Optional: make it download instead of open
    if '/upload/' in download_url:
        download_url = download_url.replace('/upload/', '/upload/fl_attachment/')

    # Ensure order marked as paid
    if order.status != "paid":
        order.status = "paid"
        order.save()

    messages.success(request, "Payment successful! Your download is ready.")
    return render(
        request,
        "payments/success.html",
        {"order": order, "download_url": download_url},
    )

@login_required
def payment_failed(request, order_id):
    order = get_object_or_404(Order, id=order_id, buyer=request.user)
    return render(request, "payments/failed.html", {"order": order})


# ---------------------------
# PayPal Webhook
# ---------------------------
@csrf_exempt
def paypal_webhook(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
    except Exception:
        return HttpResponse(status=400)

    event_type = data.get("event_type")
    resource = data.get("resource", {})

    if event_type in ("CHECKOUT.ORDER.APPROVED", "PAYMENT.CAPTURE.COMPLETED"):
        paypal_order_id = resource.get("id") or resource.get("supplementary_data", {}).get("related_ids", {}).get("order_id")
        if not paypal_order_id:
            return HttpResponse(status=400)

        try:
            order = Order.objects.filter(paypal_payment_id=paypal_order_id).first()
            if order and order.status != "paid":
                order.status = "paid"
                order.amount_paid = order.document.price
                order.save()

                Payment.objects.update_or_create(
                    order=order,
                    defaults={
                        "payment_method": "paypal",
                        "transaction_id": paypal_order_id,
                        "amount": order.amount_paid,
                        "status": "success",
                    },
                )

                _send_payment_receipt(order)
        except Exception as e:
            print("PayPal webhook error:", e)

    return HttpResponse(status=200)
