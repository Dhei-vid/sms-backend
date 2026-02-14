from django.db import models
from api.helpers import ULIDField
import datetime
from django.core.exceptions import ValidationError
from PIL import Image
import os
from api.helpers import Utils


def get_order_code_default():
    """Used as Order.code default so migrations reference the same callable."""
    return Utils.generate_reference('ORD')


def validate_file(value):
    max_size = 2 * 1024 * 1024  # 2 MB

    # Check file size
    if value.size > max_size:
        raise ValidationError("File size must not exceed 2 MB.")

    # Check if the file is an image
    try:
        Image.open(value).verify()
    except Exception:
        raise ValidationError("Uploaded file is not a valid image.")

    # Optionally, check file extension
    valid_extensions = ['.jpg', '.jpeg', '.png', '.gif']
    ext = os.path.splitext(value.name)[1].lower()
    if ext not in valid_extensions:
        raise ValidationError(
            "Unsupported file extension. Allowed extensions: .jpg, .jpeg, .png, .gif.")

    return value


def validate_items(value):
    if not isinstance(value, list) or len(value) == 0:
        raise ValidationError("Items must be a non-empty list.")
    for item in value:
        if not isinstance(item, dict):
            raise ValidationError("Each item must be a dictionary.")
        required_keys = {'product_id', 'quantity', 'price'}
        if not required_keys.issubset(item.keys()):
            raise ValidationError(
                f"Each item must contain the following keys: {', '.join(required_keys)}.")
        if Product.objects.filter(id=item['product_id']).count() == 0:
            raise ValidationError(f"Product with id {item['product_id']} does not exist.")
        if not isinstance(item['quantity'], int) or item['quantity'] <= 0:
            raise ValidationError("Quantity must be a positive integer.")
        if not isinstance(item['price'], (int, float)) or item['price'] < 0:
            raise ValidationError("Price must be a non-negative number.")
    return value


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
    name = models.CharField(max_length=255, blank=False, null=False, unique=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, blank=False, null=False)
    sale_price = models.DecimalField(max_digits=10, decimal_places=2, blank=False, null=False)
    description = models.TextField(blank=False, null=False)
    image = models.FileField(upload_to='products/', blank=False, null=False, validators=[validate_file])
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='electronics')
    rating = models.FloatField(null=True, default=0.0)
    stock = models.PositiveIntegerField(null=True, default=0)
    featured = models.BooleanField(default=False)
    in_stock = models.BooleanField(default=False)
    best_seller = models.BooleanField(default=False)
    slug = models.CharField(max_length=255, blank=True, null=True, unique=True)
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


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('others', 'Others'),
    ]

    id = ULIDField(primary_key=True, editable=False)
    creator = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.CASCADE,
        related_name='created_orders',
        null=True
    )
    updated_by = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.CASCADE,
        related_name='updated_orders',
        null=True
    )
    school = models.ForeignKey(
        'schools.School',
        related_name='school_orders',
        on_delete=models.SET_NULL,
        null=True
    )
    transaction = models.ForeignKey(
        'transactions.Transaction',
        related_name='order_transactions',
        on_delete=models.SET_NULL,
        null=True
    )
    code = models.CharField(max_length=100, unique=True, blank=False, null=False, default=get_order_code_default)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, blank=False, null=False)
    items = models.JSONField(default=list, blank=False, null=False, validators=[validate_items])
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='pending')
    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=["is_deleted", "deleted_at"])

    def __str__(self):
        return self.code
