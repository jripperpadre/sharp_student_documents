import time
from django.shortcuts import render
from django.db.models import Count, Avg
from cloudinary.utils import cloudinary_url

from documents.models import Document, Order
from documents.views import generate_preview  # import the helper from your document views


def home(request):
    # All documents (with reviews + rating annotations)
    documents = Document.objects.annotate(
        average_rating=Avg("reviews__rating"),
        reviews_count=Count("reviews"),
    )

    # Top 5 sellers by total number of paid sales
    top_sellers = (
        Order.objects.filter(status="paid")
        .values("document__seller__username")
        .annotate(sales_count=Count("id"))
        .order_by("-sales_count")[:5]
    )

    # Purchases for logged-in users
    purchased_ids = set()
    purchases = []

    if request.user.is_authenticated:
        orders = (
            Order.objects.filter(buyer=request.user, status="paid")
            .select_related("document")
        )
        for order in orders:
            doc = order.document
            download_url, _ = cloudinary_url(
                doc.file.name,
                resource_type="raw",
                sign_url=True,
                expires_at=int(time.time()) + 300,  # link valid 5 minutes
            )
            purchases.append({
                "order": order,
                "document": doc,
                "download_url": download_url,
            })
            purchased_ids.add(doc.id)

    # Add preview & access flag to each doc
    for doc in documents:
        # Flag if the logged-in user bought it
        doc.can_access_full = doc.id in purchased_ids

        # Auto-generate preview if missing
        if not doc.preview_text:
            # Attempt to read the file from storage for preview
            uploaded_file = getattr(doc.file, 'file', None)
            doc.preview_text = generate_preview(uploaded_file, doc.description)
            # Optional: save to DB for future requests
            doc.save(update_fields=['preview_text'])

    context = {
        "documents": documents,
        "top_sellers": top_sellers,
        "purchases": purchases,
    }
    return render(request, "home.html", context)
