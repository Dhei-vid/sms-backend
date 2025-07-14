from django.db import models
from django.core.exceptions import ValidationError
from schools.models import School
from stakeholders.models import Stakeholder
from users.models import CustomUser
from api.helpers import ULIDField


def validate_seats(value):
    if not isinstance(value, list):
        raise ValidationError('Seats must be a list')

    for permission in value:
        if not isinstance(permission, str):
            raise ValidationError('Each seat must be a string')
        if not permission.strip():
            raise ValidationError('Empty seat strings are not allowed')


def validate_assignees(value):
    if not isinstance(value, list):
        raise ValidationError('Assignees must be a list of objects.')

    required_keys = ['stakeholder_id', 'seat']
    # optional_keys = ['seat', 'room', ]

    for assignee in value:
        if not isinstance(assignee, dict):
            raise ValidationError('Each assignee must be a dictionary.')

        for key in required_keys:
            if key not in assignee:
                raise ValidationError(f'Missing required key: {key} in assignee.')

        if Stakeholder.objects.filter(id=assignee['stakeholder_id']).exists() is False:
            raise ValidationError(f'Stakeholder with ID {assignee["stakeholder_id"]} does not exist.')

        # for key in assignee.keys():
        #     if key not in required_keys + optional_keys:
        #         raise ValidationError(f'Invalid key: {key} in assignee.')


class Transport(models.Model):
    id = ULIDField(primary_key=True, editable=False)
    creator = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='created_buses')
    updated_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='updated_buses')
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='school_buses')
    driver = models.ForeignKey(Stakeholder, on_delete=models.SET_NULL, null=True, related_name='driven_buses')
    number = models.CharField(max_length=50)
    route = models.TextField(max_length=100, null=True, blank=True)
    cost = models.DecimalField(max_digits=10, decimal_places=2)
    seats = models.JSONField(default=list, validators=[validate_seats])  # Store seats as an array of objects
    assignees = models.JSONField(null=True, blank=True, validators=[validate_assignees])  # Store assignees as an array of objects
    status = models.CharField(max_length=50, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Bus {self.number} - {self.route}"