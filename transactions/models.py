from django.db import models
from users.models import CustomUser
from schools.models import School
from wallets.models import Wallet
from api.helpers import ULIDField
import datetime
from django.core.validators import MinValueValidator
from decimal import Decimal
from api.helpers import Utils


def generate_reference():
    return f"TXN-{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"


def get_transaction_reference_default():
    """Used as Transaction.reference default so migrations reference the same callable."""
    return Utils.generate_reference('TXN')


class Transaction(models.Model):
    id = ULIDField(primary_key=True, editable=False)
    creator = models.ForeignKey(CustomUser, related_name='created_transactions', on_delete=models.SET_NULL, null=True)
    updated_by = models.ForeignKey(CustomUser, related_name='updated_transactions', on_delete=models.SET_NULL, null=True)
    receiver = models.ForeignKey(CustomUser, related_name='received_transactions', on_delete=models.SET_NULL, null=True)
    school = models.ForeignKey(School, related_name='transactions', on_delete=models.SET_NULL, null=True)
    wallet = models.ForeignKey(Wallet, related_name='transactions', on_delete=models.SET_NULL, null=True)
    payment_type = models.CharField(max_length=15, null=True, blank=True)
    payment_method = models.CharField(max_length=15, null=True, blank=True)
    channel = models.CharField(max_length=15, null=True, blank=True)
    authorization_url = models.CharField(max_length=100, null=True, blank=True)
    access_code = models.CharField(max_length=50, null=True, blank=True)
    transaction_type = models.CharField(max_length=15, null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal(50.00), "Amount must be a positive integer")])
    date = models.DateField(null=True, blank=True, default=datetime.date.today)
    reference = models.CharField(max_length=50, null=True, blank=True, unique=True, default=get_transaction_reference_default)
    description = models.TextField(max_length=225, null=True, blank=True)
    category = models.CharField(max_length=15, null=True, blank=True)
    currency = models.CharField(max_length=10, null=True, blank=True, default='NGN')
    payment_status = models.CharField(max_length=15, null=True, blank=True, default="not complete")
    status = models.CharField(max_length=15, null=True, blank=True, default="pending")
    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=["is_deleted", "deleted_at"])

    def __str__(self):
        return f"Transaction {self.id} - {self.amount} {self.payment_type}"
