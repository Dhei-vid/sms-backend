from django.contrib import admin
from .models import ExamResult, SubjectResult

@admin.register(ExamResult)
class ExamResultAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'exam_id', 'term', 'session', 'class_name', 'total_score', 'average_score', 'position')
    search_fields = ('student__name', 'exam_id', 'term', 'session', 'class_name')

@admin.register(SubjectResult)
class SubjectResultAdmin(admin.ModelAdmin):
    list_display = ('id', 'subject', 'teacher', 'class_score', 'exam_score', 'total_score', 'grade')
    search_fields = ('subject', 'teacher__name')