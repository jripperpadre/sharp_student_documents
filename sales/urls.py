from django.urls import path
from . import views

urlpatterns = [
    path("history/", views.sales_history, name="sales_history"),
    path("export/csv/", views.export_sales_csv, name="export_sales_csv"),
]
