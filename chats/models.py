from django.db import models
from api.helpers import ULIDField
from users.models import CustomUser
from django.conf import settings


# Create your models here.
class Chat(models.Model):
    id = ULIDField( primary_key=True, editable=False)
    creator = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.CASCADE,
        related_name='created_chats',
        null=True  # Add this
    )
    updated_by = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.CASCADE,
        related_name='updated_chats',
        null=True  # Add this
    )
    title = models.CharField(max_length=255)
    participants = models.ManyToManyField(CustomUser, related_name='chats')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class Message(models.Model):
    CONTENT_TYPE_CHOICES = [
        ('text', 'Text'),
        ('image', 'Image'),
        ('video', 'Video'),
    ]

    id = ULIDField( primary_key=True, editable=False)
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    content = models.TextField()
    content_type = models.CharField(max_length=10, choices=CONTENT_TYPE_CHOICES, default='text')
    role = models.CharField(max_length=20)  # 'user' or 'model'
    model_type = models.CharField(max_length=50, null=True, blank=True)  # e.g., 'gemini-1.5-flash'
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
