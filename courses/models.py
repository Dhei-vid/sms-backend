from django.db import models
from api.helpers import ULIDField
from django.core.exceptions import ValidationError
import datetime


def validate_string_list(value):
    if not isinstance(value, list):
        raise ValidationError('Must be a list.')
    for item in value:
        if not isinstance(item, str):
            raise ValidationError('Each item must be a string.')


class Course(models.Model):
    id = ULIDField(primary_key=True, editable=False)
    school = models.ForeignKey(
        'schools.School',
        on_delete=models.SET_NULL,
        null=True,
        related_name='school_courses'
    )
    subject = models.ForeignKey(
        'subjects.Subject',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='subject_courses'
    )
    creator = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_courses'
    )
    updated_by = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='updated_courses'
    )
    lead_instructor = models.ForeignKey(
        'stakeholders.Stakeholder',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='led_courses'
    )

    title = models.CharField(max_length=255)
    applicable_grade = models.CharField(max_length=100, null=True, blank=True)
    units = models.JSONField(default=list, blank=True, validators=[validate_string_list])  # list of unit names
    topics = models.JSONField(default=list, blank=True, validators=[validate_string_list])  # list of topic names
    content_approval = models.CharField(max_length=100, null=True, blank=True)  # e.g. hod_approval, auto_publish
    is_active = models.BooleanField(default=True)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=['is_deleted', 'deleted_at'])

    def __str__(self):
        return self.title or str(self.id)


class ContentSubmission(models.Model):
    STATUS_CHOICES = [
        ('pending_review', 'Pending Review'),
        ('approved', 'Approved'),
        ('sent_back', 'Sent Back for Revision'),
    ]
    FILE_TYPE_CHOICES = [
        ('video', 'Video'),
        ('pdf', 'PDF'),
        ('ppt', 'PPT'),
        ('quiz', 'Quiz'),
        ('other', 'Other'),
    ]

    id = ULIDField(primary_key=True, editable=False)
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='content_submissions'
    )
    submitted_by = models.ForeignKey(
        'stakeholders.Stakeholder',
        on_delete=models.SET_NULL,
        null=True,
        related_name='content_submissions'
    )
    creator = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_content_submissions'
    )
    updated_by = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='updated_content_submissions'
    )

    resource_name = models.CharField(max_length=500)
    file_type = models.CharField(max_length=50, choices=FILE_TYPE_CHOICES, default='other')
    file_url = models.URLField(max_length=1000, null=True, blank=True)
    course_location = models.CharField(max_length=500, null=True, blank=True)  # e.g. "SS2 Physics / Unit 4"
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='pending_review')
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=['is_deleted', 'deleted_at'])

    def __str__(self):
        return self.resource_name or str(self.id)


class StaffAdministrativeNote(models.Model):
    """Administrative notes on a staff member (e.g. teacher), shown in activity log."""
    id = ULIDField(primary_key=True, editable=False)
    staff = models.ForeignKey(
        'stakeholders.Stakeholder',
        on_delete=models.CASCADE,
        related_name='administrative_notes'
    )
    note = models.TextField()
    created_by = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_staff_administrative_notes'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (self.note[:50] + '...') if len(self.note or '') > 50 else (self.note or str(self.id))
