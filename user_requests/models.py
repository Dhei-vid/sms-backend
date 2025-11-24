from django.db import models
from schools.models import School
from api.helpers import ULIDField
from users.models import CustomUser
import datetime
from stakeholders.models import Stakeholder


class UserRequest(models.Model):
    TYPE_CHOICES = [
        ('assignment', 'Assignment'),
        ('allocation', 'Allocation'),
        ('leave', 'Leave'),
        ('others', 'Others'),
    ]

    id = ULIDField(primary_key=True, editable=False)

    school = models.ForeignKey(
        School, related_name='school_user_requests', on_delete=models.SET_NULL, null=True
    )

    creator = models.ForeignKey(
        CustomUser, related_name='created_user_requests', on_delete=models.SET_NULL, null=True
    )

    updated_by = models.ForeignKey(
        CustomUser, related_name='updated_user_requests', on_delete=models.SET_NULL, null=True
    )

    staff_member = models.ForeignKey(
        Stakeholder, related_name='staff_member_user_requests', on_delete=models.SET_NULL, null=True
    )

    supervisor = models.ForeignKey(
        Stakeholder, related_name='supervisor_user_requests', on_delete=models.SET_NULL, null=True
    )

    coverage_staff = models.ForeignKey(
        Stakeholder, related_name='coverage_staff_user_requests', on_delete=models.SET_NULL, null=True
    )

    title = models.CharField(max_length=255)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='others')
    assignment_type = models.CharField(max_length=100, null=True, blank=True)
    duty_role_name = models.CharField(max_length=100, null=True, blank=True)
    leave_type = models.CharField(max_length=100, null=True, blank=True)
    coverage_required = models.CharField(max_length=100, null=True, blank=True)
    resource_category = models.CharField(max_length=100, null=True, blank=True)
    item_name_model = models.CharField(max_length=100, null=True, blank=True)
    asset_tag_serial_no = models.CharField(max_length=100, null=True, blank=True)
    description = models.TextField(max_length=65535)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    issued_date = models.DateField(null=True, blank=True)
    returned_date = models.DateField(null=True, blank=True)
    condition_upon_issue = models.CharField(max_length=255, null=True, blank=True)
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
