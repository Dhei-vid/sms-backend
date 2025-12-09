from django.urls import path
from .views import ProductsView, ProductDetailView, OrderDetailView, OrdersView

urlpatterns = [
    path('/products', ProductsView.as_view(), name='products-list'),
    path('/products/<str:product_id>', ProductDetailView.as_view(), name='product-detail'),
    path('/orders', OrdersView.as_view(), name='orders-list'),
    path('/orders/<str:order_id>', OrderDetailView.as_view(), name='order-detail'),
]
