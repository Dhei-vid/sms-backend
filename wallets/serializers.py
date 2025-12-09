from rest_framework import serializers
from .models import Wallet
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolBasicSerializer


class WalletBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Wallet
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'user_id',
            'balance',
            'currency',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')


class WalletRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    user = UserBasicSerializer(read_only=True)
    """
    Serializer for the CustomUser model.
    """

    class Meta:
        model = Wallet
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'user_id',
            'balance',
            'currency',
            'is_deleted',
            'status',
            'creator',
            'updated_by',
            'school',
            'user',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']
