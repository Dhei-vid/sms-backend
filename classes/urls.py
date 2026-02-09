from django.urls import path
from .views import ClassesView, ClassDetailView

urlpatterns = [
    path('', ClassesView.as_view(), name='classes-list'),
    path('/<str:class_id>', ClassDetailView.as_view(), name='class-detail'),
]
