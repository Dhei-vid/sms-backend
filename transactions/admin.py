from django.contrib import admin
from .models import Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'creator',
        'receiver',
        'amount',
        'payment_type',
        'currency',
        'status',
        'date',
    )
    list_filter = (
        'payment_type',
        'transaction_type',
        'status',
        'date',
        'school',
    )
    search_fields = (
        'id',
        'reference',
        'creator__username',
        'receiver__username',
        'school__name',
    )
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Transaction Details', {
            'fields': (
                'id', 'amount', 'payment_type', 'payment_method',
                'transaction_type', 'date', 'reference', 'channel',
                'description', 'category', 'payment_status', 'status',
            )
        }),
        ('Relationships', {
            'fields': (
                'creator', 'updated_by', 'receiver', 'school', 'wallet',
            )
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
        }),
    )
