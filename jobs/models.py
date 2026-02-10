from django.db import models
from api.helpers import ULIDField
import datetime


# Create your models here.
class Job(models.Model):
    EMPLOYMENT_CHOICES = [
        ("full time", "Full-time"),
        ("part time", "Part-time"),
        ("contract", "Contract"),
        ("temporary", "Temporary"),
        ("internship", "Internship"),
        ("freelance", "Freelance"),
        ("permanent", "Permanent"),
    ]

    STATUS_CHOICES = [
        ("active", "Active"),
        ("expired", "Expired"),
        ("draft", "Draft"),
        ("paused", "Paused"),
        ("closed", "Closed"),
    ]

    EXPERIENCE_CHOICES = [
        ("entry", "Entry"),
        ("mid", "Mid"),
        ("senior", "Senior"),
        ("lead", "Lead"),
        ("executive", "Executive"),
    ]

    CATEGORY_CHOICES = ["Technology", "Healthcare", "Finance", "Marketing", "Education", "Engineering", "Sales", "Remote Jobs"]

    id = ULIDField(primary_key=True, editable=False)
    creator = models.ForeignKey('users.CustomUser', on_delete=models.SET_NULL, null=True, related_name='created_jobs')
    updated_by = models.ForeignKey('users.CustomUser', on_delete=models.SET_NULL, null=True, related_name='updated_jobs')
    school = models.ForeignKey('schools.School', on_delete=models.CASCADE, related_name='school_jobs')
    title = models.CharField(max_length=255)
    category = models.CharField(max_length=50, null=True, blank=True)
    employment_type = models.CharField(max_length=50, null=True, blank=True, default="full time")
    expiry_date = models.DateTimeField(null=True, blank=True)
    summary = models.TextField(max_length=65535, null=True, blank=True)
    description = models.TextField(max_length=65535, null=True, blank=True)
    requirements = models.TextField(max_length=65535, null=True, blank=True)
    qualifications = models.TextField(max_length=65535, null=True, blank=True)
    salary_range = models.CharField(max_length=50, null=True, blank=True)
    allowances = models.CharField(max_length=255, null=True, blank=True)
    budget = models.DecimalField(max_digits=10, decimal_places=2, blank=False, null=False)
    status = models.CharField(max_length=10, null=True, blank=True)
    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=["is_deleted", "deleted_at"])


class JobApplication(models.Model):
    STATUS_CHOICES = [
        ("saved", "Saved"),
        ("applied", "Applied"),
    ]

    id = ULIDField(primary_key=True, editable=False)
    creator = models.ForeignKey('users.CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='created_job_applications')
    updated_by = models.ForeignKey('users.CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='updated_job_applications')
    job = models.ForeignKey(Job, on_delete=models.SET_NULL, null=True, blank=True, related_name='job_job_applications')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="saved")
    applied_date = models.DateTimeField(null=True, blank=True)
    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=["is_deleted", "deleted_at"])


class JobAttachment(models.Model):
    TYPE_CHOICES = [
        ("resume", "Resume"),
        ("cover letter", "Cover Letter"),
        ("others", "Others"),
    ]

    id = ULIDField(primary_key=True, editable=False)
    creator = models.ForeignKey('users.CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='created_application_attachments')
    updated_by = models.ForeignKey('users.CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='updated_application_attachments')
    job_application = models.ForeignKey(JobApplication, on_delete=models.SET_NULL, null=True, blank=True, related_name='job_application_attachments')
    name = models.CharField(max_length=255, null=True, blank=True)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="others")
    file = models.FileField(upload_to='attachments/')
    status = models.CharField(max_length=20, null=True, blank=True)
    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=["is_deleted", "deleted_at"])
