from django.db import models
from django.conf import settings
from documents.models import Document, Order

class Sale(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="sale")
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sales")
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="purchases")
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="sales")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.document.title} sold to {self.buyer.username} for {self.amount}"
