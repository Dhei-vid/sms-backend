from rest_framework import serializers
from .models import ContactUs
from users.serializers import UserBasicSerializer


class ContactUsBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactUs
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'full_name',
            'email',
            'subject',
            'message',
            'phone',
            'request_type',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


# CustomUserSerializer
class ContactUsRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    """
    Serializer for the CustomUser model.
    """
    class Meta:
        model = ContactUs
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'full_name',
            'email',
            'subject',
            'message',
            'phone',
            'request_type',
            'status',
            'creator',
            'updated_by',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by',  'creator_id', 'updated_by_id', 'created_at', 'updated_at']
