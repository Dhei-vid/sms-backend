from django.contrib import admin
from .models import Note


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'type',  'status', 'creator', 'school')
    list_filter = ('type', 'status', 'school')
    search_fields = ('title', 'description', 'location', 'creator__username', 'user__username', 'school__name')
    readonly_fields = ('id', 'created_at', 'updated_at')

    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'description', 'type', 'status')
        }),
        ('Relationships', {
            'fields': ('creator', 'updated_by', 'school', 'user')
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
