from rest_framework import serializers
from .models import Product, Order
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolRelationSerializer
from rest_framework.fields import SerializerMethodField
from transactions.serializers import TransactionRelationSerializer
from django.core.exceptions import ObjectDoesNotExist


class ProductBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'name',
            'price',
            'sale_price',
            'description',
            'image',
            'category',
            'rating',
            'stock',
            'featured',
            'in_stock',
            'best_seller',
            'type',
            'slug',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ProductRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolRelationSerializer(read_only=True)
    """
    Serializer for the CustomUser model.
    """
    class Meta:
        model = Product
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'name',
            'price',
            'sale_price',
            'description',
            'image',
            'category',
            'rating',
            'stock',
            'featured',
            'in_stock',
            'best_seller',
            'type',
            'slug',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'school',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator', 'creator_id', 'updated_by_id', 'created_at', 'updated_at', 'is_deleted', 'deleted_at']


class OrderBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'transaction_id',
            'code',
            'total_amount',
            'items',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'code']


class OrderRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolRelationSerializer(read_only=True)
    transaction = TransactionRelationSerializer(read_only=True)
    items_details = SerializerMethodField()
    """
    Serializer for the CustomUser model.
    """
    class Meta:
        model = Order
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'transaction_id',
            'code',
            'total_amount',
            'items',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'school',
            'transaction',
            'items_details',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator', 'creator_id', 'updated_by_id', 'created_at', 'updated_at', 'is_deleted', 'deleted_at']

    def get_items_details(self, obj):
        if not obj.items or not isinstance(obj.items, list):
            return None  # Return None if items is not set or not a list

        items_details = []
        for item in obj.items:
            try:
                product = Product.objects.get(id=item.get('product_id'))
                items_details.append({
                    'product_id': item.get('product_id'),
                    'quantity': item.get('quantity'),
                    'price': item.get('price'),
                    'product': ProductRelationSerializer(product).data if 'product_id' in item else None
                })
            except ObjectDoesNotExist:
                items_details.append({
                    'product_id': item.get('product_id'),
                    'quantity': item.get('quantity'),
                    'price': item.get('price'),
                    'product': None
                })

        return items_details
