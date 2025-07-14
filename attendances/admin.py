from django.contrib import admin
from .models import Attendance


@admin.register(Attendance)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ('id', 'stakeholder', 'class_name', 'date', 'status', 'school', 'creator', 'updated_by')
    list_filter = ('status', 'date', 'school', 'class_name')
    search_fields = ('stakeholder__name', 'class_name', 'notes', 'school__name', 'creator__username')
    readonly_fields = ('id', 'created_at', 'updated_at')

    fieldsets = (
        ('Basic Information', {
            'fields': ('stakeholder', 'class_name', 'date', 'status', 'notes')
        }),
        ('Relationships', {
            'fields': ('school', 'creator', 'updated_by')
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
