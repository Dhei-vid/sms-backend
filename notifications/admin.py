from django.contrib import admin
from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'type', 'status', 'target_audience', 'school', 'creator', 'created_at')
    list_filter = ('type', 'status', 'target_audience', 'read_users', 'created_at')
    search_fields = ('title', 'school__name',  'content', 'creator__username', 'updated_by__username')
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'content', 'type', 'status', 'target_audience')
        }),
        ('Users', {
            'fields': ('school', 'creator', 'updated_by', 'users', 'classes'),
            'description': 'Users: Select recipients of the notification.<br>'
                           'Classes: JSON format for class IDs.'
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
