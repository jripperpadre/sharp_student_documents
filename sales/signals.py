from django.db.models.signals import post_save
from django.dispatch import receiver
from documents.models import Order
from .models import Sale

@receiver(post_save, sender=Order)
def create_sale_from_order(sender, instance, created, **kwargs):
    if instance.status == "paid" and not hasattr(instance, "sale"):
        Sale.objects.create(
            order=instance,
            seller=instance.document.seller,
            buyer=instance.buyer,
            document=instance.document,
            amount=instance.document.price
        )
