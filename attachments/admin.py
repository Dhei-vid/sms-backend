from django.contrib import admin
from .models import Attachment


# Register your models here.
@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'type', 'user', 'creator', 'status', 'created_at', 'is_deleted')
    list_filter = ('status', 'type', 'is_deleted', 'created_at')
    search_fields = ('name', 'type', 'creator__email', 'status', 'user')
    readonly_fields = ('id', 'created_at', 'updated_at', 'deleted_at')

    fieldsets = (
        ('Attachment Info', {
            'fields': ('file', 'name', 'type', 'status', 'user')
        }),
        ('System', {
            'fields': ('creator', 'updated_by', 'is_deleted', 'created_at', 'updated_at', 'deleted_at'),
            'classes': ('collapse',)
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.creator = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)

    def get_queryset(self, request):
        # Show all including soft-deleted
        return super().get_queryset(request).select_related('creator', 'user')
