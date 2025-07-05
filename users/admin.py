from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser


# Register your models here.
# class CustomUserAdmin(admin.ModelAdmin):
#     add_fieldsets = (
#         (
#             None,
#             {
#                 'classes': ('wide',),
#                 'fields': (
#                     'username',
#                     'password',
#                     'first_name',
#                     'last_name',
#                     'email',
#                     'birthday',
#                     'gender',
#                     'status',
#                     'profile_image_url',
#                     'profile_image_public_id',
#                     'language_preference',
#                     'theme',
#                     'api_usage',
#                     'model_preferences',
#                     'training_data',
#                     'personalization_settings',
#                     'two_factor_enabled',
#                     'data_sharing_consent',
#                     'creator_id',
#                     'date_joined',
#                     'updated_at'
#                 )
#             }
#         ),
#     )
#
#
# admin.site.register(CustomUser, CustomUserAdmin)

@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    list_display = ('id', 'username', 'email', 'first_name', 'last_name', 'role', 'phone',  'address', 'status', 'is_active')
    list_filter = ('role', 'status', 'gender', 'is_active', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    readonly_fields = ('id', 'date_joined', 'updated_at')
    filter_horizontal = ('groups', 'user_permissions')

    fieldsets = (
        ('Personal Info', {
            'fields': ('username', 'password', 'email', 'first_name', 'last_name', 'birthday', 'gender', 'phone', 'address',)
        }),
        ('Status & Role', {
            'fields': ('role', 'status', 'is_active', 'is_staff', 'is_superuser')
        }),
        ('Permissions', {
            'fields': ('groups', 'user_permissions', 'permissions'),
        }),
        ('Profile', {
            'fields': ('profile_image_url', 'profile_image_public_id', 'language_preference', 'theme')
        }),
        ('Settings', {
            'fields': ('api_usage', 'model_preferences', 'training_data', 'personalization_settings')
        }),
        ('Security', {
            'fields': ('two_factor_enabled', 'data_sharing_consent')
        }),
        ('Relationships', {
            'fields': ('creator', 'updated_by', 'school')
        }),
        ('Timestamps', {
            'fields': ('date_joined', 'updated_at')
        })
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'username', 'password', 'email', 'first_name', 'last_name', 'phone', 'address',
                'role', 'status', 'gender', 'birthday', 'groups', 'user_permissions'
            )
        }),
    )
