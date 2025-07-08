from django.urls import path
from .views import TransportDetailView, TransportsView

urlpatterns = [
    path('', TransportsView.as_view(), name='transports-list'),
    path('/<str:transport_id>', TransportDetailView.as_view(), name='transport-detail'),
]
