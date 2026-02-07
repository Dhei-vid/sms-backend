from django.db import models
from users.models import CustomUser
from schools.models import School
from api.helpers import ULIDField
from django.core.exceptions import ValidationError
from stakeholders.models import Stakeholder
import datetime


class Attendance(models.Model):
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
        ('excused', 'Excused'),
    ]

    id = ULIDField(primary_key=True, editable=False)

    creator = models.ForeignKey(
        CustomUser, related_name='created_attendances', on_delete=models.SET_NULL, null=True
    )
    updated_by = models.ForeignKey(
        CustomUser, related_name='updated_attendances', on_delete=models.SET_NULL, null=True
    )
    school = models.ForeignKey(
        School, related_name='school_attendances', on_delete=models.CASCADE
    )

    stakeholder = models.ForeignKey(
        Stakeholder, related_name='stakeholder_attendances', on_delete=models.CASCADE)

    class_name = models.CharField(max_length=255)
    session = models.CharField(max_length=255)
    date = models.DateField(null=True, blank=True, default=datetime.date.today)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    notes = models.TextField(null=True, blank=True)
    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.stakeholder} - {self.date} - {self.status}"

    def save(self, *args, **kwargs):
        if self.stakeholder.type != 'student':
            raise ValidationError(f'Stakeholder with ID {self.stakeholder.id} is not of type "student".')
        super().save(*args, **kwargs)
