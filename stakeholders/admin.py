from django.contrib import admin
from django.utils.html import format_html
from .models import Stakeholder


# Register your models here.
@admin.register(Stakeholder)
class StakeholderAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'type',
        'phone',
        'status',
        'school_link',
        'created_at',
        'updated_at'
    )
    list_filter = ('type', 'status', 'school', 'created_at')
    search_fields = ('id', 'phone', 'position', 'business', 'grade')
    readonly_fields = ('id', 'created_at', 'updated_at')
    ordering = ('-created_at',)

    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'type', 'phone', 'status', 'user', 'school', 'creator', 'updated_by')
        }),
        ('Teacher Details', {
            'fields': ('position', 'subjects', 'class_assigned', 'assigned_classes', 'qualification', 'salary', 'bank'),
            'classes': ('collapse',),
        }),
        ('Vendor Details', {
            'fields': ('business', 'services', 'contracts'),
            'classes': ('collapse',),
        }),
        ('Student Details', {
            'fields': ('grade', 'age', 'guardian', 'performance', 'admission_number', 'school_fees', 'hostel'),
            'classes': ('collapse',),
        }),
        ('Parent Details', {
            'fields': ('children', 'relationship_to_student', 'occupation', 'address'),
            'classes': ('collapse',),
        }),
        ('Timestamps', {
            'fields': ('date_joined', 'created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    def school_link(self, obj):
        if obj.school:
            return format_html(
                '<a href="/admin/schools/school/{}/change/">{}</a>',
                obj.school.id,
                obj.school
            )
        return '-'
    school_link.short_description = 'School'

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if not obj:  # If creating a new object
            form.base_fields['creator'].initial = request.user
        form.base_fields['updated_by'].initial = request.user
        return form

    def save_model(self, request, obj, form, change):
        if not change:  # If creating a new object
            obj.creator = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)
