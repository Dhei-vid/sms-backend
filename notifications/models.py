from django.db import models
from api.helpers import ULIDField
from users.models import CustomUser
from schools.models import School
from django.core.exceptions import ObjectDoesNotExist
from django.core.exceptions import ValidationError
from django.db import transaction


def validate_users(value):
    if not isinstance(value, list):
        raise ValidationError('Users must be a list')

    with transaction.atomic():
        for user_id in value:
            if not isinstance(user_id, str):
                raise ValidationError('Each user ID must be a string')

            try:
                user = CustomUser.objects.select_for_update().get(id=user_id)
            except ObjectDoesNotExist:
                raise ValidationError(f'Invalid user ID: {user_id}')


class Notification(models.Model):
    TYPE_CHOICES = [
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('success', 'Success'),
        ('error', 'Error'),
    ]

    id = ULIDField(primary_key=True, editable=False)

    school = models.ForeignKey(
        School, related_name='school_notifications', on_delete=models.SET_NULL, null=True
    )

    creator = models.ForeignKey(
        CustomUser, related_name='created_notifications', on_delete=models.SET_NULL, null=True
    )
    updated_by = models.ForeignKey(
        CustomUser, related_name='updated_notifications', on_delete=models.SET_NULL, null=True
    )
    title = models.CharField(max_length=255)
    content = models.TextField(max_length=255)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    is_read = models.BooleanField(default=False)
    users = models.JSONField(default=list, blank=True, validators=[validate_users])
    read_users = models.JSONField(default=list, blank=True, null=True, validators=[validate_users])
    classes = models.JSONField(null=True, blank=True)  # Stores class IDs as a list
    status = models.CharField(max_length=10, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title or "Notification"
