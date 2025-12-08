from rest_framework import serializers
from .models import Product, Order
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolRelationSerializer
from rest_framework.fields import SerializerMethodField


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
            'code',
            'total_amount',
            'items',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class OrderRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolRelationSerializer(read_only=True)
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
            'code',
            'total_amount',
            'items',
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