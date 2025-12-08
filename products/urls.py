from django.urls import path
from .views import ProductsView, ProductDetailView

urlpatterns = [
    path('/products', ProductsView.as_view(), name='products-list'),
    path('/products/<str:product_id>', ProductDetailView.as_view(), name='product-detail'),
]
