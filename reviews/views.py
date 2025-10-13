from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from documents.models import Document, Order
from .models import Review, FAQ, HelpArticle, HelpCategory
from django.db.models import Q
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



# FAQ Page
def faq_view(request):
    faqs = FAQ.objects.all()
    return render(request, 'reviews/faq.html', {'faqs': faqs})

# Help Center with Search & Categories

def help_center_view(request):
    query = request.GET.get('q', '')
    category_slug = request.GET.get('category', '')

    articles = HelpArticle.objects.filter(published=True)

    if category_slug:
        articles = articles.filter(category__slug=category_slug)

    if query:
        articles = articles.filter(Q(title__icontains=query) | Q(content__icontains=query))

    categories = HelpCategory.objects.all()

    return render(request, 'reviews/help_center.html', {
        'articles': articles,
        'categories': categories,
        'query': query,
        'selected_category': category_slug
    })

# Single Help Article
def help_article_detail_view(request, pk):
    article = get_object_or_404(HelpArticle, pk=pk, published=True)
    return render(request, 'reviews/help_article_detail.html', {'article': article})

# Static Pages
def contact(request):
    return render(request, 'reviews/contact.html')

def resources(request):
    return render(request, 'reviews/resources.html')

def terms(request):
    return render(request, 'reviews/terms.html')

def privacy(request):
    return render(request, 'reviews/privacy.html')
