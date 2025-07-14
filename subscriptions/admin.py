from django.contrib import admin
from .models import Subscription


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('id', 'plan', 'cost', 'total_students', 'total_teachers', 'total_users', 'status', 'created_at', 'updated_at')
    list_filter = ('status', 'created_at', 'updated_at')
    search_fields = ('id', 'plan', 'description')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (None, {
            'fields': ('id', 'creator', 'updated_by', 'plan', 'cost', 'discount', 'description', 'status')
        }),
        ('Statistics', {
            'fields': ('total_students', 'total_teachers', 'total_users', 'duration', 'features')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )
