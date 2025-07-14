from django.urls import path
from .views import SubscriptionsView, SubscriptionDetailView

urlpatterns = [
    path('', SubscriptionsView.as_view(), name='subscriptions-list'),
    path('/<str:subscription_id>', SubscriptionDetailView.as_view(), name='subscription-detail'),
]
