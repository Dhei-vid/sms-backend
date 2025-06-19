from rest_framework import serializers
from .models import Notification
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolBasicSerializer


class NotificationBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'title',
            'content',
            'type',
            'is_read',
            'users',
            'classes',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')


class NotificationRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    users_details = UserBasicSerializer(many=True, read_only=True)
    """
    Serializer for the CustomUser model.
    """

    class Meta:
        model = Notification
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'title',
            'content',
            'type',
            'is_read',
            'users',
            'users_details',
            'classes',
            'status',
            'creator',
            'created_at',
            'updated_by',
            'school',
            'updated_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at']
