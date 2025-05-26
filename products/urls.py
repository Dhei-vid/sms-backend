from django.urls import path
from .views import ProductsView, ProductDetailView

urlpatterns = [
    path('', ProductsView.as_view(), name='products-list'),
    path('/<str:product_id>', ProductDetailView.as_view(), name='product-detail'),
]
