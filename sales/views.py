from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth
from .models import Sale
import csv
from django.http import HttpResponse

@login_required
def sales_history(request):
    sales = Sale.objects.filter(seller=request.user).select_related("buyer", "document")

    total_sales = sales.count()
    total_earnings = sales.aggregate(total=Sum("amount"))["total"] or 0

    # Group sales by month
    monthly_sales = (
        sales.annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(
            sales_count=Count("id"),
            earnings=Sum("amount"),
        )
        .order_by("month")
    )

    return render(request, "sales/sales_history.html", {
        "sales": sales,
        "total_sales": total_sales,
        "total_earnings": total_earnings,
        "monthly_sales": monthly_sales,
    })


@login_required
def export_sales_csv(request):
    sales = Sale.objects.filter(seller=request.user).select_related("buyer", "document")

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="sales_report.csv"'

    writer = csv.writer(response)
    writer.writerow(["Month", "Sales Count", "Earnings ($)"])

    monthly_sales = (
        sales.annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(
            sales_count=Count("id"),
            earnings=Sum("amount"),
        )
        .order_by("month")
    )

    for m in monthly_sales:
        writer.writerow([
            m["month"].strftime("%B %Y") if m["month"] else "",
            m["sales_count"],
            f"{m['earnings']:.2f}" if m["earnings"] else "0.00"
        ])

    return response
