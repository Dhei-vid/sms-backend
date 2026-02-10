from django.contrib import admin
from .models import Job, JobApplication, JobAttachment


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ('title', 'school', 'employment_type', 'status', 'creator', 'expiry_date', 'is_deleted')
    list_filter = ('employment_type', 'status', 'school', 'created_at', 'is_deleted')
    search_fields = ('title', 'school__name', 'creator__username', 'category')
    readonly_fields = ('id', 'created_at', 'updated_at', 'deleted_at')
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'category', 'employment_type', 'status', 'summary', 'description', 'requirements', 'qualifications')
        }),
        ('Financial Details', {
            'fields': ('salary_range', 'allowances', 'budget'),
        }),
        ('Associations', {
            'fields': ('school', 'creator', 'updated_by'),
        }),
        ('Dates', {
            'fields': ('expiry_date', 'created_at', 'updated_at', 'deleted_at'),
        }),
        ('System', {
            'fields': ('is_deleted',),
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:  # New job
            obj.creator = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ('job', 'creator', 'status', 'applied_date', 'is_deleted')
    list_filter = ('status', 'created_at', 'applied_date', 'is_deleted')
    search_fields = ('job__title', 'creator__username', 'status')
    readonly_fields = ('id', 'created_at', 'updated_at', 'deleted_at')
    fieldsets = (
        ('Application Details', {
            'fields': ('job', 'status', 'applied_date'),
        }),
        ('Associations', {
            'fields': ('creator', 'updated_by'),
        }),
        ('System', {
            'fields': ('is_deleted', 'created_at', 'updated_at', 'deleted_at'),
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:  # New application
            obj.creator = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(JobAttachment)
class JobAttachmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'type', 'job_application', 'creator', 'status', 'is_deleted')
    list_filter = ('type', 'status', 'is_deleted', 'created_at')
    search_fields = ('name', 'type', 'creator__username', 'job_application__id')
    readonly_fields = ('id', 'created_at', 'updated_at', 'deleted_at')
    fieldsets = (
        ('Attachment Details', {
            'fields': ('file', 'name', 'type', 'status', 'job_application'),
        }),
        ('Associations', {
            'fields': ('creator', 'updated_by'),
        }),
        ('System', {
            'fields': ('is_deleted', 'created_at', 'updated_at', 'deleted_at'),
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:  # New attachment
            obj.creator = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)
