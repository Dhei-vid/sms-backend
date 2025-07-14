from django.urls import path
from .views import ContactUsView, ContactUsDetailView

urlpatterns = [
    path('', ContactUsView.as_view(), name='contact-us-list'),
    path('/<str:contact_us_id>', ContactUsDetailView.as_view(), name='contact-us-detail'),
]
