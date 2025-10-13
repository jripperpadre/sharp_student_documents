import time
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponseForbidden
from django.db.models import Count, Sum, F, Q, Avg
from cloudinary.utils import cloudinary_url

from .models import Document, Order, Category
from .forms import DocumentUploadForm
from reviews.models import Review

import PyPDF2
from docx import Document as DocxDocument
import requests
from django.http import HttpResponse

from django.http import StreamingHttpResponse
import os



# -------------------------
# Helper: Generate document preview and page count
# -------------------------
def generate_preview(uploaded_file, description=""):
    """
    Returns both preview text and page count for PDFs, DOCX, TXT.
    """
    preview_text = ""
    pages = None

    if uploaded_file:
        name = uploaded_file.name.lower()
        try:
            if name.endswith(".pdf"):
                reader = PyPDF2.PdfReader(uploaded_file)
                text_pages = []
                for page in reader.pages[:3]:  # first 3 pages
                    text = page.extract_text()
                    if text:
                        text_pages.append(text)
                preview_text = "\n\n".join(text_pages)[:2000]
                pages = len(reader.pages)

            elif name.endswith(".txt"):
                content = uploaded_file.read().decode("utf-8", errors="ignore")
                paras = [p.strip() for p in content.split("\n\n") if p.strip()]
                preview_text = "\n\n".join(paras[:10])
                pages = max(1, len(paras) // 10)

            elif name.endswith(".docx"):
                docx_file = DocxDocument(uploaded_file)
                paras = [p.text for p in docx_file.paragraphs if p.text.strip()]
                preview_text = "\n\n".join(paras[:10])
                pages = max(1, len(paras) // 10)

        except Exception as e:
            print(f"Preview extraction error: {e}")

    if not preview_text and description:
        paragraphs = [p.strip() for p in description.split("\n\n") if p.strip()]
        preview_text = "\n\n".join(paragraphs[:3]) if paragraphs else description[:500]
        pages = max(1, len(paragraphs) // 3)

    return preview_text, pages

# -------------------------
# Document Browsing with Smart Search
# -------------------------
def document_list(request):
    query = request.GET.get("q", "").strip()

    documents = Document.objects.annotate(
        average_rating=Avg("reviews__rating"),
        reviews_count=Count("reviews"),
    )

    if query:
        documents = documents.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(category__name__icontains=query) |
            Q(seller__username__icontains=query)
        )

    categories = Category.objects.all()

    context = {
        "documents": documents,
        "categories": categories,
        "query": query,
    }

    return render(request, "documents/document_list.html", context)
# -------------------------
# Document Detail View
# -------------------------



# ---------------------------
# Document Detail View
# ---------------------------
@login_required
def document_detail(request, slug):
    document = get_object_or_404(
        Document.objects.annotate(
            average_rating=Avg("reviews__rating"),
            reviews_count=Count("reviews"),
        ),
        slug=slug
    )

    # Related documents
    related_documents = Document.objects.filter(
        Q(category=document.category) | Q(seller=document.seller)
    ).exclude(id=document.id)[:4]

    # Reviews
    reviews = Review.objects.filter(document=document).select_related("reviewer")

    # Check if user purchased this document
    user_orders = request.user.orders.filter(document=document, status="paid")
    can_download = user_orders.exists()

    # Generate download URL only if purchased
    download_url = None
    if can_download:
        download_url, _ = cloudinary_url(
            document.file.public_id,
            resource_type="raw",
            sign_url=True,
            expires_at=int(time.time()) + 300,  # 5 minutes
        )

    context = {
        "document": document,
        "related_documents": related_documents,
        "reviews": reviews,
        "can_download": can_download,
        "download_url": download_url,
    }

    return render(request, "documents/document_detail.html", context)


# -------------------------
# Seller Functions
# -------------------------
@login_required
def upload_document(request):
    """
    Upload a document to Cloudinary and store its metadata in the database.
    Ensures preview, pages, and Cloudinary public_id are correctly saved.
    """
    if not getattr(request.user, "is_seller", False):
        return HttpResponseForbidden("Only sellers can upload documents.")

    if request.method == "POST":
        form = DocumentUploadForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.seller = request.user

            uploaded_file = request.FILES.get("file")
            if uploaded_file:
                # Generate preview text and page count
                preview_text, pages = generate_preview(uploaded_file, doc.description)
                doc.preview_text = preview_text
                doc.pages = pages

            # Save document to database
            doc.save()

            # Optional: Ensure file is uploaded and public_id is set
            if not doc.file.public_id:
                messages.warning(request, "⚠️ File uploaded, but Cloudinary public_id is missing. Download may fail.")

            messages.success(request, "✅ Document uploaded successfully with preview.")
            return redirect("seller_dashboard")
    else:
        form = DocumentUploadForm()

    return render(request, "documents/upload_document.html", {"form": form})
@login_required
def edit_document(request, pk):
    """
    Edit an existing document. Updates preview, page count, and handles new file uploads.
    """
    document = get_object_or_404(Document, pk=pk, seller=request.user)

    if request.method == "POST":
        form = DocumentUploadForm(request.POST, request.FILES, instance=document)
        if form.is_valid():
            doc = form.save(commit=False)
            uploaded_file = request.FILES.get("file")

            if uploaded_file:
                # Generate preview and page count for new uploaded file
                preview_text, pages = generate_preview(uploaded_file, doc.description)
                doc.preview_text = preview_text
                doc.pages = pages

            doc.save()

            # Ensure public_id exists after update
            if not doc.file.public_id:
                messages.warning(request, "⚠️ File updated, but Cloudinary public_id is missing. Download may fail.")

            messages.success(request, "✅ Document updated successfully with new preview.")
            return redirect("seller_dashboard")
    else:
        form = DocumentUploadForm(instance=document)

    return render(request, "documents/edit_document.html", {"form": form, "document": document})


@login_required
def delete_document(request, pk):
    """
    Delete a document. Ensures only the seller can delete their own documents.
    """
    document = get_object_or_404(Document, pk=pk, seller=request.user)

    if request.method == "POST":
        document.delete()
        messages.success(request, "✅ Document deleted successfully.")
        return redirect("seller_dashboard")

    return render(request, "documents/delete_document.html", {"document": document})


@login_required
def seller_dashboard(request):
    if not getattr(request.user, "is_seller", False):
        return redirect("home")

    documents = Document.objects.filter(seller=request.user).annotate(
        sales_count=Count("orders", filter=Q(orders__status="paid")),
        average_rating=Avg("reviews__rating"),
        reviews_count=Count("reviews"),
    )

    total_earnings = Order.objects.filter(
        document__seller=request.user, status="paid"
    ).aggregate(
        earnings=Sum(F("document__price"))
    )["earnings"] or 0

    doc_reviews = {doc.id: Review.objects.filter(document=doc).select_related("reviewer") for doc in documents}
    all_reviews = Review.objects.filter(document__seller=request.user).select_related("reviewer", "document")

    context = {
        "documents": documents,
        "total_earnings": total_earnings,
        "form": DocumentUploadForm(),
        "doc_reviews": doc_reviews,
        "all_reviews": all_reviews,
    }
    return render(request, "documents/seller_dashboard.html", context)


# -------------------------
# Purchases & Downloads
# -------------------------

# -------------------------
# Purchases & Downloads (fixed)
# -------------------------


@login_required
def download_document(request, order_id):
    """
    Stream a purchased document from Cloudinary through Django,
    allowing redownload at any time. Shows error page if file unavailable.
    """
    order = get_object_or_404(Order, id=order_id, buyer=request.user)
    document = order.document

    # Check file existence
    if not document.file:
        messages.error(request, "⚠️ File not found for this document.")
        return render(request, "documents/download_failed.html", {"document": document})

    # Check Cloudinary public_id
    if not getattr(document.file, "public_id", None):
        messages.error(request, "⚠️ Cloudinary file ID missing. Cannot download.")
        return render(request, "documents/download_failed.html", {"document": document})

    # Generate temporary signed URL from Cloudinary
    try:
        download_url, _ = cloudinary_url(
            document.file.public_id,
            resource_type="raw",
            sign_url=True,
            expires_at=int(time.time()) + 300  # 5 minutes
        )
    except Exception as e:
        messages.error(request, f"Failed to generate download URL: {e}")
        return render(request, "documents/download_failed.html", {"document": document})

    # Stream the file from Cloudinary
    try:
        r = requests.get(download_url, stream=True)
        if r.status_code != 200:
            messages.error(request, f"Failed to fetch file from Cloudinary (status {r.status_code}).")
            return render(request, "documents/download_failed.html", {"document": document})
    except Exception as e:
        messages.error(request, f"Download failed: {e}")
        return render(request, "documents/download_failed.html", {"document": document})

    # Use filename with extension so browser saves correctly
    filename = os.path.basename(document.file.name)
    response = StreamingHttpResponse(r.iter_content(chunk_size=8192), content_type="application/octet-stream")
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response

@login_required
def my_purchases(request):
    """
    Show all purchased documents with links to the Django streaming download.
    Users can redownload files at any time.
    """
    orders = Order.objects.filter(buyer=request.user, status="paid").select_related("document")
    purchases = []

    for order in orders:
        document = order.document
        if not document.file or not document.file.public_id:
            continue

        purchases.append({
            "order": order,
            # link to our streaming download view
            "download_url": f"/documents/download/{order.id}/"
        })

    if not purchases:
        messages.info(request, "You haven’t purchased any documents or files are unavailable.")

    return render(request, "documents/my_purchases.html", {"purchases": purchases})


# -------------------------
# Orders / Checkout
# -------------------------
@login_required
def create_order(request, slug):
    document = get_object_or_404(Document, slug=slug)

    if document.seller == request.user:
        messages.error(request, "❌ You cannot purchase your own document.")
        return redirect("document_detail", slug=slug)

    if request.method == "POST":
        payment_method = request.POST.get("payment_method", "stripe")
        currency = request.POST.get("currency", "usd")

        order = Order.objects.create(
            buyer=request.user,
            document=document,
            payment_method=payment_method,
            currency=currency,
            status="pending",
            amount_paid=document.price,
        )

        if payment_method == "stripe":
            return redirect("payments:stripe_checkout", order_id=order.id)
        elif payment_method == "paypal":
            return redirect("payments:paypal_checkout", order_id=order.id)
        else:
            messages.error(request, "Invalid payment method.")
            return redirect("document_detail", slug=slug)

    return redirect("document_detail", slug=slug)
