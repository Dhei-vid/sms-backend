from django.contrib import admin
from .models import Product


# Register your models here.
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'price', 'category', 'stock', 'status', 'featured', 'created_at', 'updated_at')
    list_filter = ('category', 'status', 'featured', 'created_at', 'updated_at')
    search_fields = ('name', 'description', 'category')
    ordering = ('-created_at',)
    readonly_fields = ('id', 'created_at', 'updated_at')
