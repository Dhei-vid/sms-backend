from rest_framework import serializers
from .models import Attendance
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolBasicSerializer
from stakeholders.serializers import StakeholderRelationSerializer
from stakeholders.models import Stakeholder
from django.core.exceptions import ValidationError
from django.core.exceptions import ObjectDoesNotExist
from schools.models import School


class AttendanceBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'stakeholder_id',
            'class_name',
            'session',
            'date',
            'notes',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ('created_at', 'updated_at')


class AttendanceRelationSerializer(serializers.ModelSerializer):
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)
    stakeholder = StakeholderRelationSerializer(read_only=True)
    """
    Serializer for the CustomUser model.
    """

    class Meta:
        model = Attendance
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'stakeholder_id',
            'class_name',
            'session',
            'date',
            'notes',
            'status',
            'creator',
            'updated_by',
            'school',
            'stakeholder',
            'is_deleted',
            'created_at',
            'updated_at',
            'deleted_at'
        ]
        read_only_fields = ['id', 'creator', 'updated_by', 'creator', 'school', 'created_at', 'updated_at', 'is_deleted', 'deleted_at']


class AttendanceDataSerializer(serializers.Serializer):
    school_id = serializers.CharField()
    stakeholder_id = serializers.CharField()
    status = serializers.ChoiceField(choices=Attendance.STATUS_CHOICES)
    notes = serializers.CharField(allow_null=True, required=False)  # Allow null or string values

    def validate(self, data):
        # Validate stakeholder type
        try:
            stakeholder = Stakeholder.objects.get(id=data['stakeholder_id'])
            if stakeholder.type != 'student':
                raise ValidationError(f"Stakeholder with ID {data['stakeholder_id']} is not of type 'student'.")
        except ObjectDoesNotExist:
            raise ValidationError(f"Stakeholder with ID {data['stakeholder_id']} does not exist.")

        # Validate school existence
        if not School.objects.filter(id=data['school_id']).exists():
            raise ValidationError(f"School with ID {data['school_id']} does not exist.")

        return data


class MarkAttendanceSerializer(serializers.Serializer):
    date = serializers.DateField()
    session = serializers.CharField(max_length=255)
    class_name = serializers.CharField(max_length=255)
    data = AttendanceDataSerializer(many=True)

    def create(self, validated_data):
        attendance_records = []
        for record in validated_data['data']:
            # Check if an attendance record already exists
            attendance = Attendance.objects.filter(
                school_id=record['school_id'],
                stakeholder_id=record['stakeholder_id'],
                date=validated_data['date'],
                session=validated_data['session'],
                class_name=validated_data['class_name']
            ).first()

            if attendance:
                # Update the existing record
                if attendance.status != record['status'] or attendance.notes != record.get('note'):
                    attendance.status = record['status']
                    attendance.notes = record.get('notes')  # Update notes field
                    attendance.updated_by_id = self.context['request'].user.id  # Assuming the user is passed in context
                    attendance.save()
                    attendance_records.append(attendance)
            else:
                # Create a new record
                attendance = Attendance(
                    creator_id=self.context['request'].user.id,  # Assuming the user is passed in context
                    date=validated_data['date'],
                    session=validated_data['session'],
                    class_name=validated_data['class_name'],
                    school_id=record['school_id'],
                    stakeholder_id=record['stakeholder_id'],
                    status=record['status'],
                    notes=record.get('notes')  # Set notes field
                )
                attendance.save()
                attendance_records.append(attendance)
        return attendance_records
