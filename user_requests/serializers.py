from rest_framework import serializers
from .models import UserRequest
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolBasicSerializer
from stakeholders.serializers import StakeholderRelationSerializer


class UserRequestBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserRequest
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'supervisor_id',
            'staff_member_id',
            'coverage_staff_id',
            'title',
            'type',
            'assignment_type',
            'duty_role_name',
            'coverage_required',
            'leave_type',
            'resource_category',
            'item_name_model',
            'asset_tag_serial_no',
            'description',
            'start_date',
            'end_date',
            'issued_date',
            'returned_date',
            'condition_upon_issue',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')


class UserRequestRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    staff_member = StakeholderRelationSerializer(read_only=True)
    supervisor = StakeholderRelationSerializer(read_only=True)
    coverage_staff = StakeholderRelationSerializer(read_only=True)

    class Meta:
        model = UserRequest
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'supervisor_id',
            'staff_member_id',
            'coverage_staff_id',
            'title',
            'type',
            'assignment_type',
            'duty_role_name',
            'coverage_required',
            'leave_type',
            'resource_category',
            'item_name_model',
            'asset_tag_serial_no',
            'description',
            'start_date',
            'end_date',
            'issued_date',
            'returned_date',
            'condition_upon_issue',
            'status',
            'is_deleted',
            'creator',
            'updated_by',
            'school',
            'supervisor',
            'staff_member',
            'coverage_staff',
            'created_at',
            'updated_at',
            'deleted_at',
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator',  'creator_id', 'updated_by_id', 'created_at', 'updated_at',  'is_deleted', 'deleted_at']
