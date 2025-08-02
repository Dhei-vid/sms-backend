from django.contrib import admin
from .models import CbtExam, CbtResult


# Register your models here.
@admin.register(CbtExam)
class CbtExamAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'subject', 'school', 'creator', 'duration', 'total_questions', 'completed', 'status', 'created_at')
    list_filter = ('category', 'subject', 'completed', 'status', 'created_at')
    search_fields = ('title', 'category', 'subject', 'school__name', 'creator__username')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'category', 'subject', 'questions', 'duration', 'total_questions', 'completed', 'status')
        }),
        ('Relationships', {
            'fields': ('school', 'creator', 'updated_by', 'user')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:  # If creating a new object
            obj.creator = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(CbtResult)
class CbtResultAdmin(admin.ModelAdmin):
    list_display = ('exam', 'user', 'stakeholder', 'percentage', 'score', 'total_time_spent', 'completed_at', 'term', 'status', 'created_at')
    list_filter = ('status', 'completed_at', 'created_at')
    search_fields = ('exam__title', 'user__username', 'stakeholder__name', 'school__name')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Exam Information', {
            'fields': ('exam', 'user', 'stakeholder', 'answers', 'percentage', 'score', 'total_time_spent', 'term', 'status')
        }),
        ('Relationships', {
            'fields': ('school', 'creator', 'updated_by')
        }),
        ('Timestamps', {
            'fields': ('completed_at', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:  # If creating a new object
            obj.creator = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)