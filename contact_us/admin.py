from django.contrib import admin
from .models import ContactUs


# Register your models here.
@admin.register(ContactUs)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'full_name', 'subject', 'request_type', 'email', 'status', 'phone', 'message', 'created_at', 'updated_at')
    list_filter = ('full_name', 'status', 'subject', 'request_type', 'email', 'created_at', 'updated_at')
    search_fields = ('full_name', 'request_type', 'subject')
    ordering = ('-created_at',)
    readonly_fields = ('id', 'created_at', 'updated_at')
