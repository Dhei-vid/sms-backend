from django.urls import path
from .views import SchoolsView, SchoolDetailView

urlpatterns = [
    path('', SchoolsView.as_view(), name='schools-list'),
    path('/<str:school_id>', SchoolDetailView.as_view(), name='school-detail'),
]
