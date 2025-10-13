from django.urls import path
from . import views



urlpatterns = [
    path("", views.document_list, name="document_list"),
    path("upload/", views.upload_document, name="upload_document"),
    path("<int:pk>/edit/", views.edit_document, name="edit_document"),
    path("<int:pk>/delete/", views.delete_document, name="delete_document"),
    path("my-purchases/", views.my_purchases, name="my_purchases"),
    path("download/<int:order_id>/", views.download_document, name="download_document"),
    path("dashboard/", views.seller_dashboard, name="seller_dashboard"),
    path("<slug:slug>/buy/", views.create_order, name="create_order"),  
    path("<slug:slug>/", views.document_detail, name="document_detail"),
]
