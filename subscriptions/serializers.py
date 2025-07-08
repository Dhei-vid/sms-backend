from rest_framework import serializers
from .models import Subscription
from users.user_basic_serializers import UserInBasicSerializer


class SubscriptionBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subscription
        fields = [
            'id',
            'creator',
            'updated_by',
            'plan',
            'cost',
            'total_students',
            'total_teachers',
            'total_users',
            'duration',
            'features',
            'description',
            'discount',
            'status',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class SubscriptionRelationSerializer(serializers.ModelSerializer):
    creator = UserInBasicSerializer(read_only=True)
    updated_by = UserInBasicSerializer(read_only=True)

    class Meta:
        model = Subscription
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'plan',
            'cost',
            'total_students',
            'total_teachers',
            'total_users',
            'duration',
            'features',
            'description',
            'discount',
            'status',
            'creator',
            'updated_by',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'created_at', 'updated_at',]