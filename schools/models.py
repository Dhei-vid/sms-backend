from django.db import models
from api.helpers import ULIDField
from users.models import CustomUser
from django.core.exceptions import ValidationError
from datetime import datetime
from subscriptions.models import Subscription


# Create your models here.
# Define validators outside the model class
def validate_subscription(value):
    if not isinstance(value, dict):
        raise ValidationError('Subscription must be a dictionary')

    required_keys = ['subscription_id', 'start_date', 'end_date', 'status']
    for key in required_keys:
        if key not in value:
            raise ValidationError(f'Missing required key: {key}')

    # Validate plan
    found_subscription = Subscription.objects.filter(id=value['subscription_id']).first()
    valid_plans = [choice[0] for choice in School.SUBSCRIPTION_PLANS]
    if value['plan'] and value['plan'] not in valid_plans:
        raise ValidationError(f'Invalid plan. Must be one of: {", ".join(valid_plans)}')
    if value['subscription_id'] and not found_subscription:
        raise ValidationError(f'Subscription does not exist')

    # Validate dates
    try:
        if value['start_date']:
            datetime.fromisoformat(value['start_date'].replace('Z', '+00:00'))
        if value['end_date']:
            datetime.fromisoformat(value['end_date'].replace('Z', '+00:00'))
    except (ValueError, TypeError):
        raise ValidationError('Invalid date format. Use ISO 8601 format')

    # Validate status
    valid_statuses = [choice[0] for choice in School.SUBSCRIPTION_STATUS]
    if value['status'] and value['status'] not in valid_statuses:
        raise ValidationError(f'Invalid status. Must be one of: {", ".join(valid_statuses)}')


def validate_colors(value):
    if not isinstance(value, dict):
        raise ValidationError('Colors must be a dictionary')

    required_keys = ['primary', 'secondary', 'tertiary', 'accent']
    for key in required_keys:
        if key not in value:
            raise ValidationError(f'Missing required key: {key}')

    for key, color in value.items():
        if color and not isinstance(color, str):
            raise ValidationError(f'{key} color must be a string')
        if color and not (color.startswith('#') and len(color) in [4, 7]):
            raise ValidationError(f'Invalid hex color code for {key}. Must be in format #RGB or #RRGGBB')


def validate_logo(value):
    if not isinstance(value, dict):
        raise ValidationError('Logo must be a dictionary')

    required_keys = ['image_url', 'image_public_id', 'svg']
    for key in required_keys:
        if key not in value:
            raise ValidationError(f'Missing required key: {key}')

    if value['image_url'] and not isinstance(value['image_url'], str):
        raise ValidationError('image_url must be a string')

    if value['image_public_id'] and not isinstance(value['image_public_id'], str):
        raise ValidationError('image_public_id must be a string')

    if value['svg'] and not isinstance(value['svg'], str):
        raise ValidationError('svg must be a string')
    if value['svg'] and not (value['svg'].startswith('<svg') and value['svg'].endswith('</svg>')):
        raise ValidationError('Invalid SVG format')


def validate_term(value):
    if not isinstance(value, dict):
        raise ValidationError('Current Term must be a dictionary')
    required_keys = ['name', 'start_date', 'end_date', 'session']
    for key in required_keys:
        if key not in value:
            raise ValidationError(f'Missing required key in current term: {key}')


def validate_score(value):
    if not isinstance(value, dict):
        raise ValidationError('Score must be a dictionary')
    required_keys = ['ca', 'exam', 'total']
    for key in required_keys:
        if key not in value:
            raise ValidationError(f'Missing required key in current term: {key}')


def validate_bank(value):
    if not isinstance(value, dict):
        raise ValidationError('Current Bank must be a dictionary')
    required_keys = ['bank_name', 'bank_code', 'bank_id', 'account_name', 'account_number']
    for key in required_keys:
        if key not in value:
            raise ValidationError(f'Missing required key in current term: {key}')


def validate_timetable(value):
    if not isinstance(value, dict):
        raise ValidationError('Timetable must be a dictionary')
    required_keys = [
        'name', 'applicable_school_grade, academic_term', 'school_days', 'no_of_periods_per_day',
        'default_period_duration', 'breaks', 'periods'
    ]
    for key in required_keys:
        if key not in value:
            raise ValidationError(f'Missing required key in timetable: {key}')


def validate_classes(value):
    if not isinstance(value, list):
        raise ValidationError('Classes must be a list')

    for permission in value:
        if not isinstance(permission, str):
            raise ValidationError('Each class must be a string')
        if not permission.strip():
            raise ValidationError('Empty class strings are not allowed')


def validate_school_days(value):
    if not isinstance(value, list):
        raise ValidationError('School days must be a list')

    for permission in value:
        if not isinstance(permission, str):
            raise ValidationError('Each school day must be a string')
        if not permission.strip():
            raise ValidationError('Empty school day strings are not allowed')


def validate_subjects(value):
    if not isinstance(value, list):
        raise ValidationError('Subjects must be a list')

    for permission in value:
        if not isinstance(permission, str):
            raise ValidationError('Each subject must be a string')
        if not permission.strip():
            raise ValidationError('Empty subject strings are not allowed')


def validate_break_periods(value):
    if not isinstance(value, list):
        raise ValidationError('Break periods must be a list of dictionaries')
    for period in value:
        if not isinstance(period, dict):
            raise ValidationError('Each break period must be a dictionary')
        required_keys = ['title', 'type', 'start_time', 'end_time']
        for key in required_keys:
            if key not in period:
                raise ValidationError(f'Missing required key in break period: {key}')


class School(models.Model):
    SCHOOL_TYPES = [
        ('secondary', 'Secondary School'),
        ('college', 'College'),
        ('university', 'University'),
        ('vocational', 'Vocational Institute'),
    ]

    SUBSCRIPTION_PLANS = [
        ('basic', 'Basic'),
        ('standard', 'Standard'),
        ('premium', 'Premium'),
        ('enterprise', 'Enterprise'),
    ]

    SUBSCRIPTION_STATUS = [
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('pending', 'Pending'),
        ('cancelled', 'Cancelled'),
    ]

    # Basic Information
    id = ULIDField(primary_key=True, editable=False)
    creator = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_schools'
    )
    updated_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        related_name='updated_schools'
    )
    name = models.CharField(max_length=255)
    address = models.TextField()
    motto = models.CharField(max_length=255, null=True, blank=True)
    type = models.CharField(max_length=20, choices=SCHOOL_TYPES)
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    website = models.URLField(null=True, blank=True)
    discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, null=True, blank=True)

    # Additional School Information
    established_date = models.DateField(null=True, blank=True)
    accreditation_number = models.CharField(max_length=100, null=True, blank=True)
    license_number = models.CharField(max_length=100, null=True, blank=True)
    student_capacity = models.IntegerField(null=True, blank=True)
    current_enrollment = models.IntegerField(default=0)
    classes = models.JSONField(default=list, null=True, blank=True, validators=[validate_classes], help_text='List of classes strings')
    subjects = models.JSONField(default=list, null=True, blank=True, validators=[validate_subjects], help_text='List of subjects strings')

    subscription = models.JSONField(default=dict, null=True, blank=True, validators=[validate_subscription])
    color = models.JSONField(default=dict, null=True, blank=True, validators=[validate_colors])
    logo = models.JSONField(default=dict, null=True, blank=True, validators=[validate_logo])
    term = models.JSONField(default=dict, null=True, blank=True, validators=[validate_term])
    bank = models.JSONField(default=dict, null=True, blank=True, validators=[validate_bank])
    score = models.JSONField(default=dict, null=True, blank=True, validators=[validate_score])

    # Timetable
    timetable_name = models.CharField(max_length=100, null=True, blank=True)
    applicable_school_grade = models.CharField(max_length=50, null=True, blank=True)
    academic_term = models.CharField(max_length=50, null=True, blank=True)
    school_days = models.JSONField(default=list, null=True, blank=True, validators=[validate_school_days], help_text='List of school days strings')
    no_of_periods_per_day = models.PositiveIntegerField(null=True, blank=True)
    default_period_duration = models.PositiveIntegerField(null=True, blank=True)
    break_periods = models.JSONField(default=list, null=True, blank=True, validators=[validate_break_periods])

    # Social Media
    facebook_url = models.URLField(null=True, blank=True)
    twitter_url = models.URLField(null=True, blank=True)
    instagram_url = models.URLField(null=True, blank=True)
    linkedin_url = models.URLField(null=True, blank=True)

    # System settings (dashboard metrics)
    last_security_audit_at = models.DateTimeField(null=True, blank=True)
    system_uptime_display = models.CharField(max_length=120, null=True, blank=True)

    # Role templates (edit-role: pre-defined roles with module permissions)
    role_templates = models.JSONField(default=list, null=True, blank=True)

    # Tracking Fields
    is_active = models.BooleanField(default=True)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=["is_deleted", "deleted_at"])

    # class Meta:
    #     db_table = 'schools'
    #     ordering = ['-created_at']
    #     verbose_name = 'School'
    #     verbose_name_plural = 'Schools'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.subscription:
            self.subscription = {
                'subscription_id': None,
                'plan': None,
                'start_date': None,
                'end_date': None,
                'status': None
            }
        if not self.color:
            self.color = {
                'primary': None,
                'secondary': None,
                'tertiary': None,
                'accent': None
            }
        if not self.logo:
            self.logo = {
                'image_url': None,
                'image_public_id': None,
                'svg': None
            }
        if not self.term:
            self.term = {
                'name': None,
                'start_date': None,
                'end_date': None,
                'session': None
            }
        if not self.score:
            self.score = {
                'ca': None,
                'exam': None,
                'total': None
            }
        if not self.bank:
            self.bank = {
                'bank_name': None,
                'bank_code': None,
                'bank_id': None,
                'account_name': None,
                'account_number': None
            }
        super(School, self).save(*args, **kwargs)

