from rest_framework import serializers
from .models import Notification
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolBasicSerializer
from users.models import CustomUser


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
            'users',
            'read_users',
            'classes',
            'target_audience',
            'specifics',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')


class NotificationRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    users_details = serializers.SerializerMethodField()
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
            'users',
            'read_users',
            'users_details',
            'classes',
            'target_audience',
            'specifics',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'school',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']

    def get_users_details(self, obj):
        user_ids = obj.users or []
        users = CustomUser.objects.filter(id__in=user_ids)  # Fetch users based on IDs in the `users` array
        return UserBasicSerializer(users, many=True).data

