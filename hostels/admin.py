from django.contrib import admin
from .models import Hostel


@admin.register(Hostel)
class HostelAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'fees', 'gender', 'status', 'school', 'warden', 'created_at', 'updated_at')
    list_filter = ('status', 'school', 'warden', 'created_at', 'updated_at')
    search_fields = ('name', 'gender', 'school__name', 'warden__name')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (None, {
            'fields': ('name', 'gender', 'fees', 'status', 'school', 'warden', 'rooms', 'assignees')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
        }),
    )
