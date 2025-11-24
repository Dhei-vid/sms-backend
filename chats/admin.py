from django.contrib import admin
from .models import Chat, Message


# Register your models here.
@admin.register(Chat)
class ChatAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'creator', 'updated_by', 'school', 'created_at', 'updated_at')
    list_filter = ('created_at', 'updated_at')
    search_fields = ('title', 'type', 'creator__username', 'participants__username')
    readonly_fields = ('id', 'created_at', 'updated_at')
    filter_horizontal = ('participants',)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'chat', 'sender', 'content_type', 'role', 'model_type', 'created_at')
    list_filter = ('content_type', 'role', 'created_at')
    search_fields = ('content', 'sender__username', 'chat__title')
    readonly_fields = ('id', 'created_at', 'updated_at')