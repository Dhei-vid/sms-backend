from django.urls import path
from .views import TransactionsView, TransactionDetailView, PaymentView, PaystackCallbackView

urlpatterns = [
    path('', TransactionsView.as_view(), name='transactions-list'),
    path('/<str:transaction_id>', TransactionDetailView.as_view(), name='transaction-detail'),
    path('/service/payment', PaymentView.as_view(), name='transaction-payment'),
    path('/service/paystack-callback', PaystackCallbackView.as_view(), name='transaction-paystack-callback'),
]
