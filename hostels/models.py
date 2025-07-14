from django.db import models
from django.core.exceptions import ValidationError
from schools.models import School
from stakeholders.models import Stakeholder
from users.models import CustomUser
from api.helpers import ULIDField
from django.core.validators import MinValueValidator
from decimal import Decimal


def validate_rooms(value):
    if not isinstance(value, list):
        raise ValidationError('Rooms must be a list')

    for permission in value:
        if not isinstance(permission, str):
            raise ValidationError('Each room must be a string')
        if not permission.strip():
            raise ValidationError('Empty room strings are not allowed')


def validate_assignees(value):
    if not isinstance(value, list):
        raise ValidationError('Assignees must be a list of objects.')

    required_keys = ['stakeholder_id', 'room']

    for assignee in value:
        if not isinstance(assignee, dict):
            raise ValidationError('Each assignee must be a dictionary.')

        for key in required_keys:
            if key not in assignee:
                raise ValidationError(f'Missing required key: {key} in assignee.')

        if Stakeholder.objects.filter(id=assignee['stakeholder_id']).exists() is False:
            raise ValidationError(f'Stakeholder with ID {assignee["stakeholder_id"]} does not exist.')


class Hostel(models.Model):
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('mixed', 'Mixed'),
    ]

    id = ULIDField(primary_key=True, editable=False)
    creator = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='created_hostels')
    updated_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='updated_hostels')
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='school_hostels')
    warden = models.ForeignKey(Stakeholder, on_delete=models.SET_NULL, null=True, related_name='driven_hostels')
    name = models.CharField(max_length=50)
    gender = models.CharField(max_length=50, choices=GENDER_CHOICES)
    fees = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal(50.00), "Amount must be a positive integer")])
    rooms = models.JSONField(default=list, validators=[validate_rooms])  # Store rooms as an array of objects
    assignees = models.JSONField(null=True, blank=True, validators=[validate_assignees])  # Store assignees as an array of objects
    status = models.CharField(max_length=50, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Bus {self.name} - {self.gender}"
