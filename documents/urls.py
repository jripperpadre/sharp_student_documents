from django.urls import path
from . import views

urlpatterns = [
    # Documents
    path("", views.document_list, name="document_list"),
    path("upload/", views.upload_document, name="upload_document"),
    path("<int:pk>/edit/", views.edit_document, name="edit_document"),
    path("<int:pk>/delete/", views.delete_document, name="delete_document"),

    # Purchases & downloads
    path("my-purchases/", views.my_purchases, name="my_purchases"),
    path("download/<int:order_id>/", views.download_document, name="download_document"),

    # Seller dashboard
    path("dashboard/", views.seller_dashboard, name="seller_dashboard"),

    # Catch-all slug (must be last!)
    path("<slug:slug>/", views.document_detail, name="document_detail"),

    path("<slug:slug>/buy/", views.create_order, name="create_order"),  
]
