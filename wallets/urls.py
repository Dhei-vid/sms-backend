from django.urls import path
from .views import WalletsView, WalletDetailView, AccountBalanceView, FundWalletView, TransferFundsView, MakePaymentView

urlpatterns = [
    path('', WalletsView.as_view(), name='wallets-list'),
    path('/<str:wallet_id>', WalletDetailView.as_view(), name='wallet-detail'),
    path('/account/balance', AccountBalanceView.as_view(), name='wallet-balance'),
    path('/account/fund', FundWalletView.as_view(), name='wallet-fund'),
    path('/account/transfer', TransferFundsView.as_view(), name='wallet-transfer'),
    path('/account/payment', MakePaymentView.as_view(), name='wallet-payment'),
]
