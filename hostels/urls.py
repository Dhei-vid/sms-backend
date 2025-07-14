from django.urls import path
from .views import HostelDetailView, HostelsView, AssignHostelView

urlpatterns = [
    path('', HostelsView.as_view(), name='hostels-list'),
    path('/<str:hostel_id>', HostelDetailView.as_view(), name='hostel-detail'),
    path('/assign/room', AssignHostelView.as_view(), name='hostel-room-assign'),
]
