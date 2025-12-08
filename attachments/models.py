from django.contrib.auth.models import AbstractUser
from django.db import models
import datetime
from django.core.exceptions import ValidationError
from api.helpers import ULIDField


def validate_file(value):
    max_size = 5 * 1024 * 1024  # 5 MB
    if value.size > max_size:
        raise ValidationError("File size must not exceed 5 MB.")
    return value


# Create your models here.
class Attachment(models.Model):
    TYPE_CHOICES = [
        ("birth certificate", "Birth Certificate"),
        ("primary 6 final report card", "Primary 6 Final Report Card"),
        ("common entrance result slip", "Common Entrance Result Slip"),
        ("immunization record", "Immunization Record"),
        ("passport photo", "Passport Photo"),
        ("previous grade final report", "Previous Grade Final Report"),
        ("degree certificate", "Degree Certificate"),
        ("medical report", "Medical Report"),
        ("others", "Others")
    ]

    id = ULIDField(primary_key=True, editable=False)

    creator = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_user_attachments'
    )

    updated_by = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='updated_user_attachments'
    )

    user = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='user_attachments'
    )

    leave_request = models.ForeignKey(
        'user_requests.UserRequest',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='leave_requests_attachments'
    )

    name = models.CharField(max_length=255, null=True, blank=True)
    type = models.CharField(max_length=100, choices=TYPE_CHOICES, default="others")
    file = models.FileField(upload_to='attachments/', validators=[validate_file])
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
        return self.name
