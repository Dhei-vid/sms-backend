from django.contrib import admin
from .models import Transport


@admin.register(Transport)
class TransportAdmin(admin.ModelAdmin):
    list_display = ('id', 'number', 'route', 'status', 'school', 'driver', 'created_at', 'updated_at')
    list_filter = ('status', 'school', 'driver', 'created_at', 'updated_at')
    search_fields = ('number', 'route', 'school__name', 'driver__name')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (None, {
            'fields': ('number', 'route', 'cost', 'status', 'school', 'driver', 'seats', 'assignees')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
        }),
    )
