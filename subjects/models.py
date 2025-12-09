from django.db import models
from api.helpers import ULIDField
from django.core.exceptions import ValidationError
import datetime
from django.core.validators import MinValueValidator
from schools.models import School


def validate_content_outline_table(value):
    if not isinstance(value, list):
        raise ValidationError('Content must be a list of outlines')
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            raise ValidationError('Each outline must be a dict')
        required_keys = ['unit_definition', 'topic_definition', 'planned_pacing']
        for document in value:
            for key in required_keys:
                if key not in document:
                    raise ValidationError(f'Missing required key in document: {key} in index: {index}')


# Create your models here.
class Subject(models.Model):
    id = ULIDField(primary_key=True, editable=False)

    creator = models.ForeignKey('users.CustomUser', on_delete=models.SET_NULL, null=True, related_name='created_subjects')
    updated_by = models.ForeignKey('users.CustomUser', on_delete=models.SET_NULL, null=True, related_name='updated_subjects')
    school = models.ForeignKey(School, related_name='school_subjects', on_delete=models.SET_NULL, null=True)
    head_of_department = models.ForeignKey('stakeholders.Stakeholder', related_name='hod_subjects', on_delete=models.SET_NULL, null=True, blank=True)

    name = models.CharField(max_length=255, unique=True)
    code = models.CharField(max_length=255, unique=True, null=True, blank=True)
    applicable_grade = models.CharField(max_length=255, null=True, blank=True)
    credit_units = models.PositiveIntegerField(null=True, blank=True, validators=[MinValueValidator(1)])
    continuous_assessment = models.PositiveIntegerField(null=True, blank=True, validators=[MinValueValidator(20)])
    final_exam = models.PositiveIntegerField(null=True, blank=True, validators=[MinValueValidator(40)])
    curriculum_standard = models.CharField(max_length=255, null=True, blank=True)
    content_outline_table = models.JSONField(default=list, blank=True, validators=[validate_content_outline_table])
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
        return self.name or "Subject"
