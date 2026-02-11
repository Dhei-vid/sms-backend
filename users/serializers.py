from rest_framework import serializers
from .models import CustomUser
from schools.serializers import SchoolBasicSerializer


class UserBasicSerializer(serializers.ModelSerializer):
    """
    Basic serializer for nested user representations
    """
    class Meta:
        model = CustomUser
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'username',
            'first_name',
            'last_name',
            'middle_name',
            'email',
            'date_of_birth',
            'gender',
            'status',
            'is_active',
            'is_staff',
            'is_superuser',
            'role',
            'phone_number',
            'residential_address',
            'profile_image_url',
            'profile_image_public_id',
            'language_preference',
            'theme',
            'api_usage',
            'model_preferences',
            'training_data',
            'personalization_settings',
            'two_factor_enabled',
            'data_sharing_consent',
            'groups',
            'user_permissions',
            # 'ip_address',
            # 'last_login_ip',
            # 'ip_addresses',
            # 'last_login',
            'permissions',
            'date_joined',
            'updated_at'
        ]
        read_only_fields = ['id', 'date_joined', 'updated_at']


# CustomUserSerializer
class CustomUserSerializer(serializers.ModelSerializer):
    """
    Main serializer with nested creator and updated_by details
    """
    # creator = UserBasicSerializer(source='creator_id', read_only=True)
    # updated_by = UserBasicSerializer(source='updated_by_id', read_only=True)
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    """
    Serializer for the CustomUser model.
    """
    class Meta:
        model = CustomUser
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'username',
            'first_name',
            'last_name',
            'middle_name',
            'email',
            'date_of_birth',
            'gender',
            'status',
            'is_active',
            'is_staff',
            'is_superuser',
            'role',
            'phone_number',
            'residential_address',
            'profile_image_url',
            'profile_image_public_id',
            'language_preference',
            'theme',
            'api_usage',
            'model_preferences',
            'training_data',
            'personalization_settings',
            'two_factor_enabled',
            'data_sharing_consent',
            'groups',
            'user_permissions',
            # 'ip_address',
            # 'last_login_ip',
            # 'ip_addresses',
            # 'last_login',
            'permissions',
            'is_deleted',
            'creator',  # Nested creator object
            'updated_by',  # Nested creator object
            'school',  # Nested school object
            'date_joined',
            'updated_at',
            'deleted_at'
        ]
        read_only_fields = ['id', 'date_joined', 'updated_at']


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class GoogleSerializer(serializers.Serializer):
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    email = serializers.EmailField()
    profile_image_url = serializers.URLField(allow_null=True, allow_blank=True)
    enable_create = serializers.BooleanField(default=False)


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)
    confirm_password = serializers.CharField(required=True)

    def validate(self, data):
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError("New passwords must match")
        if len(data['new_password']) < 8:
            raise serializers.ValidationError("Password must be at least 8 characters long")
        return data


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()
