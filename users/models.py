from django.contrib.auth.models import AbstractUser
from django.db import models
import datetime
from django.core.exceptions import ValidationError
from api.helpers import ULIDField


def validate_permissions(value):
    if not isinstance(value, list):
        raise ValidationError('Permissions must be a list')

    for permission in value:
        if not isinstance(permission, str):
            raise ValidationError('Each permission must be a string')
        if not permission.strip():
            raise ValidationError('Empty permission strings are not allowed')


def validate_ip_addresses(value):
    if not isinstance(value, list):
        raise ValidationError('IP Addresses must be a list')

    for ip_address in value:
        if not isinstance(ip_address, str):
            raise ValidationError('Each IP Address must be a string')
        if not ip_address.strip():
            raise ValidationError('Empty IP Address strings are not allowed')


# Create your models here.
class CustomUser(AbstractUser):
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
    ]
    ROLE_CHOICES = [
        ('user', 'User'),
        ('admin', 'Admin'),
        ('ai-developer', 'AI Developer'),
        ('moderator', 'Moderator'),
        ('teacher', 'Teacher'),
        ('student', 'Student'),
        ('vendor', 'Vendor'),
        ('parent', 'Parent'),
        ('staff', 'Staff'),
        ('canteen', 'Canteen'),
    ]
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('suspended', 'Suspended'),
    ]
    THEME_CHOICES = [
        ('light', 'Light'),
        ('dark', 'Dark'),
    ]

    id = ULIDField(
        primary_key=True,
        editable=False
    )

    creator = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='created_custom_users'  # Changed from created_users
    )
    updated_by = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='updated_custom_users'  # Changed from updated_users
    )
    school = models.ForeignKey(
        'schools.School',
        on_delete=models.CASCADE,
        related_name='schools',
        null=True,
        blank=True
    )

    middle_name = models.CharField(max_length=20, null=True, blank=True)
    phone_number = models.CharField(max_length=20, null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, default='other')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='user')
    residential_address = models.CharField(max_length=500, null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')
    profile_image_url = models.URLField(max_length=500, null=True, blank=True)
    profile_image_public_id = models.CharField(max_length=200, null=True, blank=True)
    language_preference = models.CharField(max_length=10, default='en')
    theme = models.CharField(max_length=10, choices=THEME_CHOICES, default='light')
    api_usage = models.IntegerField(default=0)
    model_preferences = models.JSONField(default=list, blank=True)
    training_data = models.JSONField(default=list, blank=True)
    personalization_settings = models.JSONField(default=dict, blank=True)
    two_factor_enabled = models.BooleanField(default=False)
    data_sharing_consent = models.BooleanField(default=True)
    permissions = models.JSONField(default=list, blank=True, validators=[validate_permissions], help_text='List of permission strings')
    ip_address = models.CharField(max_length=20, null=True, blank=True)
    last_login_ip = models.CharField(max_length=20, null=True, blank=True)
    ip_addresses = models.JSONField(default=list, blank=True, validators=[validate_ip_addresses], help_text='List of IP Addresses strings')

    is_deleted = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=["is_deleted", "deleted_at"])

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.username})"
