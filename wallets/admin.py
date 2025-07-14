# Python
from django.contrib import admin
from wallets.models import Wallet


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'school', 'balance', 'currency', 'status', 'created_at', 'updated_at')
    search_fields = ('id', 'user__username', 'currency', 'status',  'school__name')
    list_filter = ('status', 'currency', 'created_at')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)
    fieldsets = (
        ('Relationships', {
            'fields': ('creator', 'updated_by', 'school', 'user')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
