from django.db import models
from stakeholders.models import Stakeholder
from users.models import CustomUser
from api.helpers import ULIDField
from schools.models import School

grade_choices = [('A+', 'A+'), ('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D'), ('E', 'E'), ('F', 'F')]


class SubjectResult(models.Model):
    id = ULIDField(primary_key=True, editable=False)
    subject = models.CharField(max_length=255)
    teacher = models.ForeignKey(Stakeholder, on_delete=models.SET_NULL, null=True, related_name='subject_results')
    class_score = models.FloatField()
    exam_score = models.FloatField()
    first_ca = models.FloatField(null=True, blank=True, default=0)
    second_ca = models.FloatField(null=True, blank=True, default=0)
    total_score = models.FloatField()
    grade = models.CharField(max_length=2, choices=grade_choices)
    remarks = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.subject} - {self.grade}'


class ExamResult(models.Model):
    id = ULIDField(primary_key=True, editable=False)
    creator = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='created_exam_results')
    updated_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='updated_exam_results')
    school = models.ForeignKey(School, related_name='school_exam_results', on_delete=models.SET_NULL, null=True)
    student = models.ForeignKey(Stakeholder, on_delete=models.CASCADE, related_name='exam_results')
    exam_id = models.CharField(max_length=255, null=True, blank=True)
    term = models.CharField(max_length=255)
    session = models.CharField(max_length=255)
    class_name = models.CharField(max_length=255)
    grade = models.CharField(max_length=255, null=True, blank=True)
    subject_results = models.ManyToManyField(SubjectResult, related_name='exam_results')
    total_score = models.IntegerField(default=0)
    average_score = models.FloatField(null=True, blank=True, default=0.0)
    position = models.IntegerField(null=True, blank=True, default=0)
    teacher_remarks = models.TextField(null=True, blank=True)
    principal_remarks = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.student} - {self.exam_id}'