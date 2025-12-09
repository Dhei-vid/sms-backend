from rest_framework import serializers
from .models import Transaction
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolBasicSerializer
from wallets.serializers import WalletBasicSerializer


class TransactionBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'receiver_id',
            'school_id',
            'wallet_id',
            'payment_type',
            'payment_method',
            'transaction_type',
            'amount',
            'date',
            'reference',
            'description',
            'category',
            'currency',
            'channel',
            'authorization_url',
            'access_code',
            'payment_status',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at', 'reference')


class TransactionRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    receiver = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    wallet = WalletBasicSerializer(read_only=True)

    class Meta:
        model = Transaction
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'receiver_id',
            'school_id',
            'wallet_id',
            'payment_type',
            'payment_method',
            'transaction_type',
            'amount',
            'date',
            'reference',
            'description',
            'category',
            'currency',
            'channel',
            'authorization_url',
            'access_code',
            'payment_status',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'receiver',
            'school',
            'wallet',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = [
            'id',
            'creator',
            'updated_by',
            'receiver',
            'school',
            'wallet',
            'created_at',
            'updated_at',
            'deleted_at',
            'is_deleted',
        ]
