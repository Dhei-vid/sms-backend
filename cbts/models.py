from django.db import models
from stakeholders.models import Stakeholder
from users.models import CustomUser
from api.helpers import ULIDField
from schools.models import School
from django.core.exceptions import ValidationError
from django.utils import timezone
import datetime
from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from subjects.models import Subject
from django.core.validators import MinValueValidator


def validate_array_objects(value):
    if not isinstance(value, list):
        raise ValidationError('Items must be a list of objects.')

    for item in value:
        if not isinstance(item, dict):
            raise ValidationError('Each item must be a dictionary.')


def validate_applicable_subjects_ids(value):
    if not isinstance(value, list):
        raise ValidationError('Subjects must be a list')

    with transaction.atomic():
        for subject_id in value:
            if not isinstance(subject_id, str):
                raise ValidationError('Each subject id must be a string')

            try:
                Subject.objects.select_for_update().get(id=subject_id)
            except ObjectDoesNotExist:
                raise ValidationError(f'Invalid subject id: {subject_id}')


def validate_assigned_invigilators_ids(value):
    if not isinstance(value, list):
        raise ValidationError('Invigilators must be a list')

    with transaction.atomic():
        for invigilator_id in value:
            if not isinstance(invigilator_id, str):
                raise ValidationError('Each invigilator id must be a string')

            try:
                Stakeholder.objects.select_for_update().get(id=invigilator_id)
            except ObjectDoesNotExist:
                raise ValidationError(f'Invalid invigilator id: {invigilator_id}')


# Create your models here.
class CbtExam(models.Model):
    TYPE_CHOICES = [
        ('general', 'general'),
        ('personal', 'Personal'),
        ('others', 'Others'),
    ]

    id = ULIDField(primary_key=True, editable=False)

    creator = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='created_cbt_exams')
    updated_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='updated_cbt_exams')
    school = models.ForeignKey(School, related_name='school_cbt_exams', on_delete=models.SET_NULL, null=True)
    user = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='user_cbt_exams')

    title = models.CharField(max_length=255)
    category = models.CharField(max_length=255)
    subject = models.CharField(max_length=255)
    questions = models.JSONField(null=True, blank=True, validators=[validate_array_objects])
    duration = models.PositiveIntegerField(null=True, blank=True)
    total_questions = models.PositiveIntegerField(null=True, blank=True)
    completed = models.BooleanField(default=False)
    assessment_name = models.CharField(max_length=225, null=True, blank=True)
    assessment_type = models.CharField(max_length=225, null=True, blank=True)
    applicable_grades = models.CharField(max_length=225, null=True, blank=True)
    applicable_subjects = models.CharField(max_length=225, null=True, blank=True)
    applicable_subjects_ids = models.JSONField(default=list, blank=True, null=True, validators=[validate_applicable_subjects_ids])
    total_marks_available = models.PositiveIntegerField(null=True, blank=True, validators=[MinValueValidator(100)])
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='others')
    schedule_date = models.DateField(null=True, blank=True)
    schedule_time = models.TimeField(null=True, blank=True)
    location_venue = models.CharField(max_length=225, null=True, blank=True)
    assigned_invigilators_ids = models.JSONField(default=list, blank=True, null=True, validators=[validate_assigned_invigilators_ids])
    paper_submission_date = models.DateField(null=True, blank=True)
    paper_submission_time = models.TimeField(null=True, blank=True)
    score_submission_date = models.DateField(null=True, blank=True)
    score_submission_time = models.TimeField(null=True, blank=True)
    final_grade = models.PositiveIntegerField(null=True, blank=True, validators=[MinValueValidator(100)])
    scale_type = models.CharField(max_length=225, null=True, blank=True)
    status = models.CharField(max_length=225, null=True, blank=True)
    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=["is_deleted", "deleted_at"])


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

