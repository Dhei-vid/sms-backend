from django.db import models
from stakeholders.models import Stakeholder
from users.models import CustomUser

class SubjectResult(models.Model):
    subject = models.CharField(max_length=255)
    teacher = models.ForeignKey(Stakeholder, on_delete=models.SET_NULL, null=True, related_name='subject_results')
    class_score = models.FloatField()
    exam_score = models.FloatField()
    total_score = models.FloatField()
    grade = models.CharField(max_length=1, choices=[('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D'), ('E', 'E'), ('F', 'F')])
    remarks = models.TextField(null=True, blank=True)

    def __str__(self):
        return f'{self.subject} - {self.grade}'

class ExamResult(models.Model):
    creator = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='created_exam_results')
    updated_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='updated_exam_results')
    student = models.ForeignKey(Stakeholder, on_delete=models.CASCADE, related_name='exam_results')
    exam_id = models.CharField(max_length=255)
    term = models.CharField(max_length=255)
    session = models.CharField(max_length=255)
    class_name = models.CharField(max_length=255)
    grade = models.CharField(max_length=255)
    subject_results = models.ManyToManyField(SubjectResult, related_name='exam_results')
    total_score = models.FloatField()
    average_score = models.FloatField()
    position = models.IntegerField()
    teacher_remarks = models.TextField(null=True, blank=True)
    principal_remarks = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.student} - {self.exam_id}'