from rest_framework import serializers
from .models import Chat, Message
from .services.chat_service import ChatService
from users.serializers import UserBasicSerializer
from schools.serializers import SchoolBasicSerializer


class MessageSerializer(serializers.ModelSerializer):
    sender = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            'id',
            'content',
            'content_type',
            'role',
            'model_type',
            'sender',
            'created_at'
        ]

    def get_sender(self, obj):
        if obj.sender:
            return {
                'id': obj.sender.id,
                'first_name': obj.sender.first_name,
                'last_name': obj.sender.last_name,
                'username': obj.sender.username,
                'role': obj.sender.role
            }
        return None


class ChatSerializer(serializers.ModelSerializer):
    messages = serializers.SerializerMethodField()
    participants = serializers.SerializerMethodField()
    creator = UserBasicSerializer(read_only=True)
    updated_by = UserBasicSerializer(read_only=True)
    school = SchoolBasicSerializer(read_only=True)

    class Meta:
        model = Chat
        fields = [
            'id',
            'creator_id',
            'updated_by_id',
            'school_id',
            'title',
            'participants',
            'messages',
            'type',
            'is_deleted',
            'creator',
            'updated_by',
            'school',
            'created_at',
            'updated_at',
            'deleted_at'
        ]

    def get_messages(self, obj):
        messages = self.context.get('messages')
        if messages is not None:
            return MessageSerializer(messages, many=True).data
        return MessageSerializer(obj.messages.all().order_by('created_at'), many=True).data

    def get_participants(self, obj):
        return [{
            'id': user.id,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'username': user.username,
            'role': user.role
        } for user in obj.participants.all()]


class ChatRequestSerializer(serializers.Serializer):
    message = serializers.CharField(required=True)
    title = serializers.CharField(required=False, allow_null=True)
    id = serializers.CharField(required=False, allow_null=True)
    attachments = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        default=list,
        # allow_empty=True,
        # allow_null=True,
    )
    content_type = serializers.CharField(
        required=False,
        default='text/plain'
    )
    type = serializers.CharField(required=False, allow_null=True)
    school_id = serializers.CharField(required=False, allow_null=True)
    recipient_id = serializers.CharField(required=False, allow_null=True)
    model_type = serializers.ChoiceField(
        choices=ChatService.CHAT_MODELS,
        required=False,
        default=ChatService.gemini_1_5_flash
    )
    use_embedded_data = serializers.BooleanField(
        required=False,
        default=False
    )
    save_chat = serializers.BooleanField(
        required=False,
        default=False
    )
    history = serializers.ListField(
        child=serializers.DictField(
            child=serializers.CharField(required=True)
        ),
        required=False,
        default=list
    )


    def validate_content_type(self, value):
        allowed_types = ['text/plain', 'text/markdown', 'text/html']
        if value not in allowed_types:
            raise serializers.ValidationError(f"Content type must be one of: {', '.join(allowed_types)}")
        return value
