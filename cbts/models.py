from django.db import models
from stakeholders.models import Stakeholder
from users.models import CustomUser
from api.helpers import ULIDField
from schools.models import School
from django.core.exceptions import ValidationError
from django.utils import timezone


def validate_array_objects(value):
    if not isinstance(value, list):
        raise ValidationError('Items must be a list of objects.')

    for item in value:
        if not isinstance(item, dict):
            raise ValidationError('Each item must be a dictionary.')


# Create your models here.
class CbtExam(models.Model):
    id = ULIDField(primary_key=True, editable=False)
    creator = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='created_cbt_exams')
    updated_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='updated_cbt_exams')
    school = models.ForeignKey(School, related_name='school_cbt_exams', on_delete=models.SET_NULL, null=True)
    user = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='user_cbt_exams')
    title = models.CharField(max_length=255)
    category = models.CharField(max_length=255)
    subject = models.CharField(max_length=255)
    questions = models.JSONField(null=True, blank=True, validators=[validate_array_objects])
    duration = models.IntegerField()
    total_questions = models.IntegerField()
    completed = models.BooleanField(default=False)
    status = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class CbtResult(models.Model):
    id = ULIDField(primary_key=True, editable=False)
    creator = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='created_cbt_results')
    updated_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='updated_cbt_results')
    school = models.ForeignKey(School, related_name='school_cbt_results', on_delete=models.SET_NULL, null=True)
    user = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='user_cbt_results')
    exam = models.ForeignKey(CbtExam, on_delete=models.SET_NULL, null=True, related_name='exam_cbt_results')
    stakeholder = models.ForeignKey(Stakeholder, on_delete=models.SET_NULL, null=True, related_name='exam_cbt_results')
    answers = models.JSONField(null=True, blank=True, validators=[validate_array_objects])
    percentage = models.IntegerField()
    score = models.IntegerField()
    total_time_spent = models.IntegerField()
    completed_at = models.DateTimeField(null=True, blank=True, default=timezone.now)
    term = models.CharField(max_length=255, null=True, blank=True)
    status = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

