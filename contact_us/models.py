from django.db import models
from api.helpers import ULIDField
from users.models import CustomUser


class ContactUs(models.Model):
    TYPE_CHOICES = [
        ('demo', 'Demo'),
        ('complaint', 'Complaint'),
        ('general', 'General'),
    ]

    id = ULIDField(primary_key=True, editable=False)

    creator = models.ForeignKey(
        CustomUser, related_name='created_contact_us', on_delete=models.SET_NULL, null=True
    )
    updated_by = models.ForeignKey(
        CustomUser, related_name='updated_contact_us', on_delete=models.SET_NULL, null=True
    )
    full_name = models.CharField(max_length=50)
    email = models.EmailField(max_length=50)
    subject = models.CharField(max_length=100)
    message = models.CharField(max_length=225)
    phone = models.CharField(max_length=50, null=True, blank=True)
    request_type = models.CharField(max_length=10, null=True, blank=True, choices=TYPE_CHOICES, default='demo')
    status = models.CharField(max_length=10, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.full_name or "ContactUs"
