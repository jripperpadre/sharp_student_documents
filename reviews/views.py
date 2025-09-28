from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from documents.models import Document, Order
from .models import Review
from .forms import ReviewForm

@login_required
def add_review(request, document_id):
    document = get_object_or_404(Document, id=document_id)

    # Only allow if user purchased the document
    if not Order.objects.filter(document=document, buyer=request.user, status="paid").exists():
        messages.error(request, "You can only review documents you purchased.")
        return redirect("document_detail", slug=document.slug)

    if request.method == "POST":
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.document = document
            review.reviewer = request.user
            review.save()
            messages.success(request, "Review submitted successfully.")
            return redirect("document_detail", slug=document.slug)
    else:
        form = ReviewForm()

    return render(request, "reviews/add_review.html", {"form": form, "document": document})
