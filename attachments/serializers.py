from rest_framework import serializers
from .models import Attachment
from users.serializers import UserBasicSerializer
from user_requests.models import UserRequest


class AttachmentBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attachment
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'user_id',
            'leave_request_id',
            'name',
            'type',
            'file',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')

    def validate_file(self, value):
        max_size = 5 * 1024 * 1024  # 5 MB
        if value.size > max_size:
            raise serializers.ValidationError("File size must not exceed 5 MB.")
        return value


class AttachmentRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    user = UserBasicSerializer(read_only=True)
    leave_request = serializers.SerializerMethodField()

    class Meta:
        model = Attachment
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'user_id',
            'leave_request_id',
            'file',
            'name',
            'type',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'user',
            'leave_request',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']

    def get_leave_request(self, obj):
        from user_requests.serializers import UserRequestBasicSerializer

        leave_request = UserRequest.objects.get(id=obj.leave_request_id)
        return UserRequestBasicSerializer(leave_request).data
