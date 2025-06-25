# Python
from django.contrib import admin
from wallets.models import Wallet


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ('id', 'user_id', 'balance', 'currency', 'status', 'created_at', 'updated_at')
    search_fields = ('id', 'user_id__username', 'currency', 'status')
    list_filter = ('status', 'currency', 'created_at')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)
    fieldsets = (
        (None, {
            'fields': ('id', 'user_id', 'balance', 'currency', 'status')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )