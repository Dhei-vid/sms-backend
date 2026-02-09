from django.db import models
from api.helpers import ULIDField
from django.core.exceptions import ValidationError
import datetime
from schools.models import School


# Create your models here.
class Class(models.Model):
    """
    Class model representing a class/grade level in a school.
    Each class is tied to a school but can be accessed by admin without school_id filter.
    """
    id = ULIDField(primary_key=True, editable=False)

    creator = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_classes'
    )
    updated_by = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        related_name='updated_classes'
    )
    school = models.ForeignKey(
        School,
        related_name='school_classes',
        on_delete=models.CASCADE,
        null=True
    )

    name = models.CharField(max_length=255, help_text='Class name (e.g., "JSS 1", "SSS 2", "Grade 5")')
    code = models.CharField(max_length=50, null=True, blank=True, help_text='Class code (e.g., "JSS1", "SSS2")')
    level = models.CharField(max_length=50, null=True, blank=True, help_text='Class level (e.g., "Junior Secondary", "Senior Secondary")')
    capacity = models.PositiveIntegerField(null=True, blank=True, help_text='Maximum number of students')
    current_enrollment = models.PositiveIntegerField(default=0, help_text='Current number of enrolled students')
    class_teacher_id = models.CharField(max_length=26, null=True, blank=True, help_text='ID of the class teacher (Stakeholder)')
    description = models.TextField(null=True, blank=True, help_text='Additional description or notes')
    status = models.CharField(max_length=20, null=True, blank=True, default='active', help_text='Class status (active, inactive, etc.)')
    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['name']
        indexes = [
            models.Index(fields=['school', 'status']),
            models.Index(fields=['name']),
        ]

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=["is_deleted", "deleted_at"])

    def __str__(self):
        return f"{self.name} ({self.school.name if self.school else 'No School'})"
