from rest_framework import serializers
from .models import Chat, Message


class MessageSerializer(serializers.ModelSerializer):
    sender = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ['id', 'content', 'content_type', 'role', 'model_type', 'sender', 'created_at']

    def get_sender(self, obj):
        if obj.sender:
            return {
                'id': obj.sender.id,
                'username': obj.sender.username
            }
        return None


class ChatSerializer(serializers.ModelSerializer):
    messages = MessageSerializer(many=True, read_only=True)
    participants = serializers.SerializerMethodField()

    class Meta:
        model = Chat
        fields = ['id', 'title', 'participants', 'messages', 'created_at', 'updated_at']

    def get_participants(self, obj):
        return [{
            'id': user.id,
            'username': user.username
        } for user in obj.participants.all()]
