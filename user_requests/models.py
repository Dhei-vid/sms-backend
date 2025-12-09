from django.db import models
from schools.models import School
from api.helpers import ULIDField
from users.models import CustomUser
import datetime
from stakeholders.models import Stakeholder
from django.core.exceptions import ObjectDoesNotExist
from django.core.exceptions import ValidationError
from django.db import transaction


def validate_staffs(value):
    if not isinstance(value, list):
        raise ValidationError('Applicable staffs must be a list')

    with transaction.atomic():
        for stakeholder_id in value:
            if not isinstance(stakeholder_id, str):
                raise ValidationError('Each stakeholder id must be a string')

            try:
                Stakeholder.objects.select_for_update().get(id=stakeholder_id)
            except ObjectDoesNotExist:
                raise ValidationError(f'Invalid stakeholder id: {stakeholder_id}')


class LeavePolicy(models.Model):
    id = ULIDField(primary_key=True, editable=False)

    school = models.ForeignKey(
        School, related_name='school_leave_policies', on_delete=models.SET_NULL, null=True
    )

    creator = models.ForeignKey(
        CustomUser, related_name='created_leave_policies', on_delete=models.SET_NULL, null=True
    )

    updated_by = models.ForeignKey(
        CustomUser, related_name='updated_leave_policies', on_delete=models.SET_NULL, null=True
    )

    name = models.CharField(max_length=50)
    applicable_staff = models.CharField(max_length=50, null=True, blank=True)
    applicable_staffs = models.JSONField(default=list, blank=True, null=True, validators=[validate_staffs])
    max_days = models.PositiveIntegerField()
    accrual_period = models.CharField(max_length=50, null=True, blank=True)
    minimum_notice = models.PositiveIntegerField()
    effective_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=50, null=True, blank=True)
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


class UserRequest(models.Model):
    TYPE_CHOICES = [
        ('assignment', 'Assignment'),
        ('allocation', 'Allocation'),
        ('leave', 'Leave'),
        ('others', 'Others'),
    ]

    LEAVE_TYPE_CHOICES = [
        ('annual', 'Annual'),
        ('sick', 'Sick'),
        ('personal', 'Personal'),
        ('maternity', 'Maternity'),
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

    leave_policy = models.ForeignKey(
        LeavePolicy, on_delete=models.SET_NULL, null=True, related_name='leave_policy_leave_requests'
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
        return f"User Request {self.id} - {self.type} ({self.start_date} - {self.end_date})"
