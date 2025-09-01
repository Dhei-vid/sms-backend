from django.contrib import admin
from .models import School


# Register your models here.
@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ('name', 'type', 'email', 'get_subscription_status', 'current_enrollment', 'is_active')
    list_filter = ('type', 'is_active', 'created_at')
    search_fields = ('name', 'email', 'phone')
    readonly_fields = ('id', 'created_at', 'updated_at')

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'type', 'motto', 'address', 'phone', 'email', 'website', 'discount', 'status')
        }),
        ('School Details', {
            'fields': ('established_date', 'accreditation_number', 'license_number',
                      'student_capacity', 'current_enrollment', 'term', 'bank', 'score'),
        }),
        ('Subscription', {
            'fields': ('subscription',),
            'description': 'JSON format: {"plan": "", "start_date": "", "end_date": "", "status": ""}'
        }),
        ('Branding', {
            'fields': (
                'color',
                'logo'
            ),
            'description': 'Colors: {"primary": "#hex", "secondary": "#hex", "tertiary": "#hex", "accent": "#hex"}<br>'
                         'Logo: {"image_url": "", "image_public_id": "", "svg": ""}'
        }),
        ('Social Media', {
            'fields': ('facebook_url', 'twitter_url', 'instagram_url', 'linkedin_url'),
            'classes': ('collapse',)
        }),
        ('System', {
            'fields': ('is_active', 'creator', 'updated_by', 'created_at', 'updated_at'),
            'classes': ('collapse',), 'subjects': ('collapse',)
        })
    )

    def get_subscription_status(self, obj):
        return obj.subscription.get('status', '-') if obj.subscription else '-'
    get_subscription_status.short_description = 'Subscription Status'

    def save_model(self, request, obj, form, change):
        if not change:  # If creating new object
            obj.creator = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)
