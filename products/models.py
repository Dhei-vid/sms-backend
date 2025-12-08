from django.db import models
from api.helpers import ULIDField
import datetime


# Create your models here.
class Product(models.Model):
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('unavailable', 'Unavailable'),
        ('others', 'Others'),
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
        ('food', 'Food'),
        ('drinks', 'Drinks'),
        ('snacks', 'Snacks'),
        ('daily specials', 'Daily Specials'),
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
    school = models.ForeignKey(
        'schools.School',
        related_name='school_products',
        on_delete=models.SET_NULL,
        null=True
    )
    name = models.CharField(max_length=255, blank=False, null=False)
    price = models.DecimalField(max_digits=10, decimal_places=2, blank=False, null=False)
    sale_price = models.DecimalField(max_digits=10, decimal_places=2, blank=False, null=False)
    description = models.TextField(blank=False, null=False)
    image = models.FileField(upload_to='products/', blank=False, null=False)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='electronics')
    rating = models.FloatField(null=True, default=0.0)
    stock = models.PositiveIntegerField(null=True, default=0)
    featured = models.BooleanField(default=False)
    in_stock = models.BooleanField(default=False)
    best_seller = models.BooleanField(default=False)
    type = models.CharField(max_length=255, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')
    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=["is_deleted", "deleted_at"])

    def __str__(self):
        return self.name
