from rest_framework import serializers
from .models import School
from users.user_basic_serializers import UserInBasicSerializer


class SchoolBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'name',
            'address',
            'motto',
            'type',
            'phone',
            'email',
            'website',
            'term',
            'discount',
            'established_date',
            'accreditation_number',
            'license_number',
            'student_capacity',
            'current_enrollment',
            'subscription',
            'color',
            'logo',
            'facebook_url',
            'twitter_url',
            'instagram_url',
            'linkedin_url',
            'is_active',
            'classes',
            'subjects',
            'status',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class SchoolRelationSerializer(serializers.ModelSerializer):
    creator = UserInBasicSerializer(read_only=True)
    updated_by = UserInBasicSerializer(read_only=True)

    class Meta:
        model = School
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'name',
            'address',
            'motto',
            'type',
            'phone',
            'email',
            'website',
            'term',
            'discount',
            'established_date',
            'accreditation_number',
            'license_number',
            'student_capacity',
            'current_enrollment',
            'subscription',
            'color',
            'logo',
            'facebook_url',
            'twitter_url',
            'instagram_url',
            'linkedin_url',
            'is_active',
            'classes',
            'subjects',
            'status',
            'creator',
            'updated_by',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_email(self, value):
        """Validate email format and uniqueness"""
        if School.objects.filter(email=value).exists():
            raise serializers.ValidationError("A school with this email already exists.")
        return value

    def validate_phone(self, value):
        """Validate phone number format"""
        if not value.replace('+', '').isdigit():
            raise serializers.ValidationError("Phone number must contain only digits and + symbol.")
        return value


