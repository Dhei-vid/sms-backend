from django.urls import path
from .views import TransactionsView, TransactionDetailView, PaymentView

urlpatterns = [
    path('', TransactionsView.as_view(), name='transactions-list'),
    path('/<str:transaction_id>', TransactionDetailView.as_view(), name='transaction-detail'),
    path('/service/payment', PaymentView.as_view(), name='transaction-payment'),
]
