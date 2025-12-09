from django.db import models
from schools.models import School
from api.helpers import ULIDField
from users.models import CustomUser
import datetime
from django.core.exceptions import ValidationError
from django.db import transaction
from stakeholders.models import Stakeholder


def validate_specifics(value):
    if not isinstance(value, list):
        raise ValidationError('Specifics must be a list')

    with transaction.atomic():
        for item in value:
            if not isinstance(item, str):
                raise ValidationError('Each specific item must be a string')


class Schedule(models.Model):
    TYPE_CHOICES = [
        ('notice', 'Notice'),
        ('exam', 'Exam'),
        ('event', 'Event'),
        ('meeting', 'Meeting'),
        ('others', 'Others'),
    ]

    TARGET_CHOICES = [
        ('general', 'General'),
        ('private', 'Private'),
        ('others', 'Others'),
    ]

    id = ULIDField(primary_key=True, editable=False)

    school = models.ForeignKey(
        School, related_name='school_schedules', on_delete=models.SET_NULL, null=True
    )

    creator = models.ForeignKey(
        CustomUser, related_name='created_schedules', on_delete=models.SET_NULL, null=True
    )
    updated_by = models.ForeignKey(
        CustomUser, related_name='updated_schedules', on_delete=models.SET_NULL, null=True
    )

    invigilator = models.ForeignKey(
        Stakeholder, related_name='invigilator_schedules', on_delete=models.SET_NULL, null=True
    )

    title = models.CharField(max_length=255)
    description = models.TextField(max_length=1000)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='notice')
    date = models.DateField(null=True, blank=True, default=datetime.date.today)
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    location = models.CharField(max_length=255, null=True, blank=True)
    target_audience = models.CharField(max_length=20, choices=TARGET_CHOICES, default='general')
    specifics = models.JSONField(null=True, blank=True, validators=[validate_specifics])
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
