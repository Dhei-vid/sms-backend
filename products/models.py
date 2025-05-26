from django.db import models
from api.helpers import ULIDField


# Create your models here.
class Product(models.Model):
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('unavailable', 'Unavailable'),
    ]

    CATEGORY_CHOICES = [
        ('electronics', 'Electronics'),
        ('fashion', 'Fashion'),
        ('home', 'Home'),
        ('beauty', 'Beauty'),
        ('sports', 'Sports'),
        ('toys', 'Toys'),
        ('books', 'Books'),
        ('automotive', 'Automotive'),
        ('health', 'Health'),
        ('grocery', 'Grocery'),
        ('accessories', 'Accessories'),
        ('travel', 'Travel'),
        ('other', 'Other'),
    ]

    id = ULIDField(primary_key=True, editable=False)
    creator = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.CASCADE,
        related_name='created_products',
        null=True
    )
    updated_by = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.CASCADE,
        related_name='updated_products',
        null=True
    )
    name = models.CharField(max_length=255, blank=False, null=False)
    price = models.DecimalField(max_digits=10, decimal_places=2, blank=False, null=False)
    description = models.TextField(blank=False, null=False)
    image = models.URLField(blank=False, null=False)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='electronics')
    rating = models.FloatField(null=True, default=0.0)
    stock = models.PositiveIntegerField(null=True, default=0)
    featured = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name
