from django.db import models
from api.helpers import ULIDField
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
import datetime
from django.core.validators import MinValueValidator


# Create your models here.
def validate_subjects(value):
    if not isinstance(value, list):
        raise ValidationError('Subjects must be a list of strings')
    for item in value:
        if not isinstance(item, str):
            raise ValidationError('Each subject must be a string')


def validate_services(value):
    if not isinstance(value, list):
        raise ValidationError('Services must be a list of strings')
    for item in value:
        if not isinstance(item, str):
            raise ValidationError('Each service must be a string')


def validate_contracts(value):
    if not isinstance(value, list):
        raise ValidationError('Contracts must be a list')
    required_keys = ['id', 'title', 'value', 'start_date', 'end_date', 'status']
    valid_statuses = ['active', 'completed', 'terminated']

    for contract in value:
        if not isinstance(contract, dict):
            raise ValidationError('Each contract must be a dictionary')
        for key in required_keys:
            if key not in contract:
                raise ValidationError(f'Missing required key in contract: {key}')
        if contract['status'] not in valid_statuses:
            raise ValidationError(f'Invalid contract status. Must be one of: {", ".join(valid_statuses)}')


def validate_performance(value):
    if not isinstance(value, dict):
        raise ValidationError('Performance must be a dictionary')
    required_keys = ['gpa', 'attendance']
    for key in required_keys:
        if key not in value:
            raise ValidationError(f'Missing required key in performance: {key}')


def validate_school_fees(value):
    if not isinstance(value, dict):
        raise ValidationError('School Fees must be a dictionary')
    required_keys = ['paid', 'total', 'expected', 'total_paid', 'total_owed', 'discount', 'last_payment']
    for key in required_keys:
        if key not in value:
            raise ValidationError(f'Missing required key: {key}')


def validate_hostel(value):
    if not isinstance(value, dict):
        raise ValidationError('Hostel must be a dictionary')

    required_keys = ['hostel_id', 'room', 'amount_paid', 'date_assigned']
    for key in required_keys:
        if key not in value:
            raise ValidationError(f'Missing required key: {key}')


def validate_transport(value):
    if not isinstance(value, dict):
        raise ValidationError('Transport must be a dictionary')

    required_keys = ['transport_id', 'seat', 'amount_paid', 'date_assigned']
    for key in required_keys:
        if key not in value:
            raise ValidationError(f'Missing required key: {key}')


def validate_bank(value):
    if not isinstance(value, dict):
        raise ValidationError('Current Bank must be a dictionary')
    required_keys = ['bank_name', 'bank_code', 'bank_id', 'account_name', 'account_number']
    for key in required_keys:
        if key not in value:
            raise ValidationError(f'Missing required key in current term: {key}')


def validate_children(value):
    if not isinstance(value, list):
        raise ValidationError('Children must be a list')

    with transaction.atomic():
        for child_id in value:
            if not isinstance(child_id, str):
                raise ValidationError('Each child ID must be a string')

            try:
                child = Stakeholder.objects.select_for_update().get(id=child_id)
                if child.type != 'student':
                    raise ValidationError(f'Stakeholder {child_id} is not a student')
            except ObjectDoesNotExist:
                raise ValidationError(f'Invalid student ID: {child_id}')


def validate_assigned_classes(value):
    if not isinstance(value, list):
        raise ValidationError('Assigned classes must be a list')

    for permission in value:
        if not isinstance(permission, str):
            raise ValidationError('Each assigned classes must be a string')
        if not permission.strip():
            raise ValidationError('Empty assigned classes strings are not allowed')


def validate_teaching_duty(value):
    if not isinstance(value, dict):
        raise ValidationError('Teaching Duty must be a dictionary')
    required_keys = ['class_grade',  'subject', 'day', 'period', 'classroom']
    for key in required_keys:
        if key not in value:
            raise ValidationError(f'Missing required key in teaching duty: {key}')


def validate_non_teaching_duty(value):
    if not isinstance(value, dict):
        raise ValidationError('Non Teaching Duty must be a dictionary')
    required_keys = ['duty_type',  'date', 'start_time', 'end_time']
    for key in required_keys:
        if key not in value:
            raise ValidationError(f'Missing required key in non teaching duty: {key}')


class Stakeholder(models.Model):
    STAKEHOLDER_TYPES = [
        ('teacher', 'Teacher'),
        ('vendor', 'Vendor'),
        ('student', 'Student'),
        ('parent', 'Parent'),
        ('staff', 'Staff'),
    ]

    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    ]

    id = ULIDField(primary_key=True)
    user = models.OneToOneField('users.CustomUser', on_delete=models.SET_NULL, null=True, related_name='user_stakeholders')
    creator = models.ForeignKey('users.CustomUser', on_delete=models.SET_NULL, null=True, related_name='created_stakeholders')
    updated_by = models.ForeignKey('users.CustomUser', on_delete=models.SET_NULL, null=True, related_name='updated_stakeholders')
    primary_contact = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='primary_contact_students')
    emergency_contact = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='emergency_contact_students')
    school = models.ForeignKey('schools.School', on_delete=models.CASCADE, null=True, related_name='school_stakeholders')
    type = models.CharField(max_length=10, choices=STAKEHOLDER_TYPES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')

    # Teacher specific fields
    position = models.CharField(max_length=100, null=True, blank=True)
    subjects = models.JSONField(default=list, blank=True, validators=[validate_subjects])
    class_assigned = models.CharField(max_length=50, null=True, blank=True)
    assigned_classes = models.JSONField(default=list, blank=True, null=True, validators=[validate_assigned_classes])
    qualification = models.CharField(max_length=100, null=True, blank=True)
    salary = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    admission_number = models.CharField(max_length=100, null=True, blank=True, unique=True)
    school_fees = models.JSONField(default=dict, null=True, blank=True, validators=[validate_school_fees])
    hostel = models.JSONField(default=dict, null=True, blank=True, validators=[validate_hostel])
    transport = models.JSONField(default=dict, null=True, blank=True, validators=[validate_transport])

    # Vendor specific fields
    business = models.CharField(max_length=100, null=True, blank=True)
    services = models.JSONField(default=list, blank=True, validators=[validate_services])
    contracts = models.JSONField(default=list, blank=True, validators=[validate_contracts])

    # Student specific fields
    grade = models.CharField(max_length=50, null=True, blank=True)
    age = models.PositiveIntegerField(null=True, blank=True)
    performance = models.JSONField(default=dict, blank=True, null=True, validators=[validate_performance])
    bank = models.JSONField(default=dict, null=True, blank=True, validators=[validate_bank])

    # Parent specific fields
    children = models.JSONField(default=list, blank=True, validators=[validate_children])
    relationship_to_student = models.CharField(max_length=50, null=True, blank=True)
    occupation = models.CharField(max_length=100, null=True, blank=True)

    # New Fields
    current_previous_school = models.CharField(max_length=100, null=True, blank=True)
    last_grade_completed = models.CharField(max_length=100, null=True, blank=True)
    common_exam_score = models.CharField(max_length=50, null=True, blank=True)
    performance_highlights = models.CharField(max_length=100, null=True, blank=True)
    transfer_reason = models.CharField(max_length=255, null=True, blank=True)
    stage = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1, "Stage must be a positive integer greater or equal to 1")])
    admin_notes = models.TextField(max_length=1000, null=True, blank=True)
    initial_status = models.CharField(max_length=50, null=True, blank=True)
    parent_name = models.CharField(max_length=100, null=True, blank=True)
    parent_email = models.EmailField(max_length=255, null=True, blank=True)
    emergency_contact_and_phone = models.CharField(max_length=255, null=True, blank=True)
    employment_type = models.CharField(max_length=255, null=True, blank=True)
    annual_leave_entitlement = models.CharField(max_length=255, null=True, blank=True)
    school_email = models.EmailField(max_length=255, null=True, blank=True, unique=True)
    teaching_duty = models.JSONField(default=dict, null=True, blank=True, validators=[validate_teaching_duty])
    non_teaching_duty = models.JSONField(default=dict, null=True, blank=True, validators=[validate_non_teaching_duty])
    is_deleted = models.BooleanField(default=False)

    # Timestamp fields
    date_joined = models.DateTimeField(null=True, blank=True, default=timezone.now)
    contract_start_date = models.DateField(null=True, blank=True)
    contract_end_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=["is_deleted", "deleted_at"])

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['school', 'type']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"{self.type} - {self.id}"

    def clean(self):
        super().clean()
        if not self.performance:
            self.performance = {
                'gpa': None,
                'attendance': None,
            }
        if not self.school_fees:
            self.school_fees = {
                'paid': False,
                'total': 0,
                'expected': 0,
                'total_paid': 0,
                'total_owed': 0,
                'discount': 0,
                'last_payment': None,
            }
        if not self.hostel:
            self.hostel = {
                'hostel_id': None,
                'room': None,
                'amount_paid': 0,
                'date_assigned': None,
            }
        if not self.transport:
            self.transport = {
                'transport_id': None,
                'seat': None,
                'amount_paid': 0,
                'date_assigned': None,
            }
        if not self.bank:
            self.bank = {
                'bank_name': None,
                'bank_code': None,
                'bank_id': None,
                'account_name': None,
                'account_number': None,
            }
        if not self.teaching_duty:
            self.teaching_duty = {
                'creator_id': None,
                'class_grade': None,
                'subject': None,
                'day': None,
                'period': None,
                'classroom': None,
                'created_at': models.DateTimeField(auto_now_add=True),
            }
        if not self.non_teaching_duty:
            self.non_teaching_duty = {
                'creator_id': None,
                'duty_type': None,
                'date': None,
                'start_time': None,
                'end_time': None,
                'created_at': models.DateTimeField(auto_now_add=True),
            }
