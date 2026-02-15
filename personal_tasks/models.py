from django.db import models
from api.helpers import ULIDField
from users.models import CustomUser
from schools.models import School
import datetime


class PersonalTask(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
    ]

    TYPE_CHOICES = [
        ('study', 'Study'),
        ('personal', 'Personal'),
        ('other', 'Other'),
    ]

    id = ULIDField(primary_key=True, editable=False)

    user = models.ForeignKey(
        CustomUser,
        related_name='personal_tasks',
        on_delete=models.CASCADE,
    )
    school = models.ForeignKey(
        School,
        related_name='personal_tasks',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    creator = models.ForeignKey(
        CustomUser,
        related_name='created_personal_tasks',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    task_name = models.CharField(max_length=255)
    task_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='study')
    deadline = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=['is_deleted', 'deleted_at'])

    def __str__(self):
        return self.task_name
