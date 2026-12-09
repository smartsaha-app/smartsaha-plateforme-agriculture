import datetime
from django.db import models
from django.conf import settings


class Tender(models.Model):
    STATUS_CHOICES = [
        ('OPEN', 'Ouvert'),
        ('CLOSED', 'Clôturé'),
    ]

    reference = models.CharField(max_length=50, unique=True, editable=False, help_text="e.g., AO-2026-001")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tenders_created')
    product = models.ForeignKey('catalogue.Product', on_delete=models.SET_NULL, null=True, blank=True, related_name='tenders')
    product_name = models.CharField(max_length=255, help_text="Ex: Maïs grain premium")
    volume = models.DecimalField(max_digits=12, decimal_places=2, help_text="Volume demandé (en tonnes)")
    deadline = models.DateField()
    target_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, help_text="Prix cible (Ar/kg)")
    quality_criteria = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.reference

    def save(self, *args, **kwargs):
        if not self.reference:
            year = datetime.date.today().year
            count = Tender.objects.filter(reference__startswith=f"AO-{year}-").count() + 1
            self.reference = f"AO-{year}-{count:03d}"
        super().save(*args, **kwargs)

    @property
    def offers_count(self):
        return self.offers.count()

    @property
    def is_open(self):
        return self.status == 'OPEN' and self.deadline >= datetime.date.today()


class TenderOffer(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'En attente'),
        ('ACCEPTED', 'Accepté'),
        ('REJECTED', 'Refusé'),
    ]

    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name='offers')
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tender_offers')
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.DecimalField(max_digits=12, decimal_places=2, help_text="Quantité proposée (en tonnes)")
    message = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['unit_price']
        unique_together = ('tender', 'seller')  # une offre par vendeur et par appel d'offres

    def __str__(self):
        return f"Offre de {self.seller.username} sur {self.tender.reference}"