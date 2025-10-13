import time
from django.shortcuts import render
from django.db.models import Count, Avg
from cloudinary.utils import cloudinary_url

from documents.models import Document, Order
from documents.views import generate_preview  # helper for text preview


def home(request):
    # Annotate documents with average ratings and review counts
    documents = Document.objects.annotate(
        average_rating=Avg("reviews__rating"),
        reviews_count=Count("reviews"),
    )

    # Top 5 sellers by total number of paid sales (include first name + username)
    top_sellers = (
        Order.objects.filter(status="paid")
        .values(
            "document__seller__id",
            "document__seller__first_name",
            "document__seller__username",
        )
        .annotate(sales_count=Count("id"))
        .order_by("-sales_count")[:5]
    )

    # Purchases for logged-in user
    purchased_ids = set()
    purchases = []

    if request.user.is_authenticated:
        orders = (
            Order.objects.filter(buyer=request.user, status="paid")
            .select_related("document")
        )
        for order in orders:
            doc = order.document

            # ✅ Use doc.file.public_id or doc.file.url instead of doc.file.name
            public_id = getattr(doc.file, "public_id", None)
            if public_id:
                download_url, _ = cloudinary_url(
                    public_id,
                    resource_type="raw",
                    sign_url=True,
                    expires_at=int(time.time()) + 300,  # link valid 5 minutes
                )
            else:
                download_url = getattr(doc.file, "url", "")

            purchases.append({
                "order": order,
                "document": doc,
                "download_url": download_url,
            })
            purchased_ids.add(doc.id)

    # Add preview and access info for each document
    for doc in documents:
        # Flag if the logged-in user purchased it
        doc.can_access_full = doc.id in purchased_ids

        # Generate preview text if missing
        if not doc.preview_text:
            try:
                uploaded_file = getattr(doc.file, "file", None)
                doc.preview_text = generate_preview(uploaded_file, doc.description)
                doc.save(update_fields=["preview_text"])
            except Exception:
                doc.preview_text = doc.description[:300] + "..."

    context = {
        "documents": documents,
        "top_sellers": top_sellers,
        "purchases": purchases,
    }
    return render(request, "home.html", context)
