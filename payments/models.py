# payments/models.py
from django.db import models
from documents.models import Order


class Payment(models.Model):
    PAYMENT_METHODS = [
        ("stripe", "Stripe"),
        ("paypal", "PayPal"),
        ("bank", "Direct Bank Transfer"),
    ]

    STATUSES = [
        ("pending", "Pending"),
        ("success", "Success"),
        ("failed", "Failed"),
    ]

    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name="payment"
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHODS
    )
    transaction_id = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="Gateway transaction ID (Stripe PI, PayPal ID, etc.)"
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Final amount paid"
    )
    currency = models.CharField(
        max_length=10,
        default="USD",
        help_text="Currency of the transaction"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUSES,
        default="pending"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)  # ✅ keep track of changes

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.payment_method} - {self.status} (${self.amount})"
