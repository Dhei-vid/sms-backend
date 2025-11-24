from django.db import models
from api.helpers import ULIDField
from users.models import CustomUser
from schools.models import School
import datetime


# Create your models here.
class Chat(models.Model):
    TYPE_CHOICES = [
        ('ai', 'AI'),
        ('general', 'General'),
        ('staff', 'Staff'),
    ]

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

    school = models.ForeignKey(
        School,
        related_name='school_chats',
        on_delete=models.SET_NULL,
        null=True
    )

    title = models.CharField(max_length=255)
    participants = models.ManyToManyField(CustomUser, related_name='chats')
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, blank=True, null=True)
    is_deleted = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = datetime.datetime.now()
        self.save(update_fields=["is_deleted", "deleted_at"])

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
