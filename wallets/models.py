from django.db import models
from django.core.exceptions import ValidationError
from schools.models import School
from api.helpers import ULIDField
from users.models import CustomUser
from django.core.validators import MinValueValidator
from decimal import Decimal


class Wallet(models.Model):
    id = ULIDField(primary_key=True, editable=False)

    school = models.ForeignKey(
        School, related_name='school_wallets', on_delete=models.SET_NULL, null=True
    )

    creator = models.ForeignKey(
        CustomUser, related_name='created_wallets', on_delete=models.SET_NULL, null=True
    )
    updated_by = models.ForeignKey(
        CustomUser, related_name='updated_wallets', on_delete=models.SET_NULL, null=True
    )

    user = models.OneToOneField(
        CustomUser, related_name='user_wallets', unique=True, on_delete=models.CASCADE
    )

    balance = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, validators=[MinValueValidator(Decimal(100.00), "Amount must be a positive integer")], default=0.00)
    currency = models.CharField(max_length=10, null=True, blank=True, default='NGN')
    status = models.CharField(max_length=10, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        # Validate that the user exists and is not linked to another wallet
        if not CustomUser.objects.filter(id=self.user.id).exists():
            raise ValidationError(f"User with ID {self.user.id} does not exist.")
        if Wallet.objects.filter(user_id=self.user.id).exclude(id=self.id).exists():
            raise ValidationError(f"User with ID {self.user.id} is already linked to another wallet.")

    def save(self, *args, **kwargs):
        self.clean()  # Perform validation before saving
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Wallet {self.id} - User {self.user}"
