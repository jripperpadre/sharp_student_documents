# sharp_student_documents/urls.py (project urls)
from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from . views import home

urlpatterns = [
    path("admin/", admin.site.urls),
    path('', home, name='home'),  # home page
    path("accounts/", include("accounts.urls")),
    path("payments/", include("payments.urls")),
    path("sales/", include("sales.urls")),
    path('documents/', include('documents.urls')),
    path("reviews/", include("reviews.urls")), 


]


