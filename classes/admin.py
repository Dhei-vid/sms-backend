from django.contrib import admin
from .models import Class


@admin.register(Class)
class ClassAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'code', 'school', 'level', 'capacity', 'current_enrollment', 'status', 'is_deleted', 'created_at']
    list_filter = ['status', 'is_deleted', 'school', 'level']
    search_fields = ['name', 'code', 'school__name']
    readonly_fields = ['id', 'created_at', 'updated_at', 'deleted_at']
