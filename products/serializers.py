from rest_framework import serializers
from .models import Product
from users.serializers import UserBasicSerializer


class ProductBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'name',
            'price',
            'description',
            'image',
            'category',
            'rating',
            'stock',
            'featured',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


# CustomUserSerializer
class ProductRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    """
    Serializer for the CustomUser model.
    """
    class Meta:
        model = Product
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'name',
            'price',
            'description',
            'image',
            'category',
            'rating',
            'stock',
            'featured',
            'status',
            'creator',
            'updated_by',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by',  'creator_id', 'updated_by_id', 'created_at', 'updated_at']
