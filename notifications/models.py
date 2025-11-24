from django.db import models
from api.helpers import ULIDField
from users.models import CustomUser
from schools.models import School
from django.core.exceptions import ObjectDoesNotExist
from django.core.exceptions import ValidationError
from django.db import transaction
import datetime


def validate_classes(value):
    if not isinstance(value, list):
        raise ValidationError('Classes must be a list')

    with transaction.atomic():
        for item in value:
            if not isinstance(item, str):
                raise ValidationError('Each class item must be a string')


def validate_specifics(value):
    if not isinstance(value, list):
        raise ValidationError('Specifics must be a list')

    with transaction.atomic():
        for item in value:
            if not isinstance(item, str):
                raise ValidationError('Each specific item must be a string')


def validate_users(value):
    if not isinstance(value, list):
        raise ValidationError('Users must be a list')

    with transaction.atomic():
        for user_id in value:
            if not isinstance(user_id, str):
                raise ValidationError('Each user id must be a string')

            try:
                user = CustomUser.objects.select_for_update().get(id=user_id)
            except ObjectDoesNotExist:
                raise ValidationError(f'Invalid user id: {user_id}')


class Notification(models.Model):
    TYPE_CHOICES = [
        ('info', 'Info'),
        ('notice', 'Notice'),
        ('log', 'Log'),
        ('warning', 'Warning'),
        ('success', 'Success'),
        ('error', 'Error'),
    ]

    TARGET_CHOICES = [
        ('general', 'General'),
        ('private', 'Private'),
        ('others', 'Others'),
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
    content = models.TextField(max_length=1000)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='info')
    users = models.JSONField(default=list, blank=True, validators=[validate_users])
    read_users = models.JSONField(default=list, blank=True, null=True, validators=[validate_users])
    classes = models.JSONField(null=True, blank=True, validators=[validate_classes])
    target_audience = models.CharField(max_length=20, choices=TARGET_CHOICES, default='general')
    specifics = models.JSONField(null=True, blank=True, validators=[validate_specifics])
    status = models.CharField(max_length=20, null=True, blank=True)
    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=["is_deleted", "deleted_at"])

    def __str__(self):
        return self.title or "Notification"
