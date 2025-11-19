from django.db import models
from schools.models import School
from api.helpers import ULIDField
from users.models import CustomUser
import datetime


class Note(models.Model):
    TYPE_CHOICES = [
        ('system', 'System'),
        ('custom', 'Custom'),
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
    description = models.TextField(max_length=1000)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='notice')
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
