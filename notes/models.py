from django.db import models
from schools.models import School
from api.helpers import ULIDField
from users.models import CustomUser
import datetime
from django.core.exceptions import ObjectDoesNotExist
from django.core.exceptions import ValidationError
from django.db import transaction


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


class Note(models.Model):
    TYPE_CHOICES = [
        ('system', 'System'),
        ('custom', 'Custom'),
        ('lesson', 'Lesson'),
        ('others', 'Others'),
    ]

    id = ULIDField(primary_key=True, editable=False)

    school = models.ForeignKey(
        School, related_name='school_notes', on_delete=models.SET_NULL, null=True
    )

    creator = models.ForeignKey(
        CustomUser, related_name='created_notes', on_delete=models.SET_NULL, null=True
    )

    updated_by = models.ForeignKey(
        CustomUser, related_name='updated_notes', on_delete=models.SET_NULL, null=True
    )

    user = models.ForeignKey(
        CustomUser, related_name='user_notes', on_delete=models.SET_NULL, null=True
    )

    title = models.CharField(max_length=255)
    description = models.TextField(max_length=65535)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='lesson')
    users_favorite = models.JSONField(default=list, blank=True, null=True, validators=[validate_users])
    duration = models.CharField(max_length=50, null=True, blank=True)
    learning_objectives = models.CharField(max_length=225, null=True, blank=True)
    instructional_materials = models.CharField(max_length=225, null=True, blank=True)
    teaching_activities = models.TextField(max_length=65535, null=True, blank=True)
    assessment = models.CharField(max_length=100, null=True, blank=True)
    status = models.CharField(max_length=10, null=True, blank=True)
    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=["is_deleted", "deleted_at"])

    def __str__(self):
        return self.title or "Schedule"
