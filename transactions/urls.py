from django.urls import path
from .views import TransactionsView, TransactionDetailView, PaymentView, PaymentCallbackView, TransferMoneyView

urlpatterns = [
    path('', TransactionsView.as_view(), name='transactions-list'),
    path('/<str:transaction_id>', TransactionDetailView.as_view(), name='transaction-detail'),
    path('/service/payment', PaymentView.as_view(), name='transaction-payment'),
    path('/service/transfer', TransferMoneyView.as_view(), name='transaction-transfer'),
    path('/service/payment-callback', PaymentCallbackView.as_view(), name='transaction-payment-callback'),
]
