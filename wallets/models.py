# Python
from django.db import models
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from schools.models import School


class Wallet(models.Model):
    id = models.CharField(max_length=26, primary_key=True, editable=False, unique=True)
    creator_id = models.ForeignKey(User, related_name='created_wallets', on_delete=models.SET_NULL, null=True, blank=True)
    updated_by_id = models.ForeignKey(User, related_name='updated_wallets', on_delete=models.SET_NULL, null=True, blank=True)
    school_id = models.ForeignKey(School, related_name='wallets', on_delete=models.SET_NULL, null=True, blank=True)
    user_id = models.ForeignKey(User, related_name='wallet', on_delete=models.CASCADE, unique=True)  # Required and unique
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    currency = models.CharField(max_length=10, default='USD')
    status = models.CharField(max_length=10, choices=[('active', 'Active'), ('inactive', 'Inactive')], default='active')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        # Validate that the user exists and is not linked to another wallet
        if not User.objects.filter(id=self.user_id.id).exists():
            raise ValidationError(f"User with ID {self.user_id.id} does not exist.")
        if Wallet.objects.filter(user_id=self.user_id.id).exclude(id=self.id).exists():
            raise ValidationError(f"User with ID {self.user_id.id} is already linked to another wallet.")

    def save(self, *args, **kwargs):
        self.clean()  # Perform validation before saving
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Wallet {self.id} - User {self.user_id.id}"
