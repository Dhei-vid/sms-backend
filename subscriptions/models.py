from django.db import models
from users.models import CustomUser
from api.helpers import ULIDField
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator


def validate_features(value):
    if not isinstance(value, list):
        raise ValidationError('Features must be a list')

    for permission in value:
        if not isinstance(permission, str):
            raise ValidationError('Each feature must be a string')
        if not permission.strip():
            raise ValidationError('Empty features strings are not allowed')


class Subscription(models.Model):
    id = ULIDField(primary_key=True, editable=False)
    creator = models.ForeignKey(CustomUser, related_name='created_subscriptions', on_delete=models.SET_NULL, null=True, blank=True)
    updated_by = models.ForeignKey(CustomUser, related_name='updated_subscriptions', on_delete=models.SET_NULL, null=True, blank=True)
    plan = models.CharField(max_length=100)
    cost = models.DecimalField(max_digits=10, decimal_places=2)
    total_students = models.PositiveIntegerField(null=True, blank=True, default=100)
    total_teachers = models.PositiveIntegerField(null=True, blank=True, default=10)
    total_users = models.PositiveIntegerField(null=True, blank=True, default=110)
    duration = models.PositiveIntegerField(null=True, blank=True, default=1, validators=[MaxValueValidator(12, "Value should be equal or less than 12")])
    features = models.JSONField(default=list, blank=True, validators=[validate_features], help_text='List of features strings')
    description = models.TextField(max_length=225, null=True, blank=True)
    discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=15, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.plan or "Unnamed Subscription"
