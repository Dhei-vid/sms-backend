from django.urls import path
from .views import UsersView, UserDetailView, BulkUsersAddView, AdmissionRegisterView

urlpatterns = [
    path('', UsersView.as_view(), name='users-list'),
    path('/<str:user_id>', UserDetailView.as_view(), name='user-detail'),
    path('/bulk/add', BulkUsersAddView.as_view(), name='bulk-users-add'),
    path('/admission/register', AdmissionRegisterView.as_view(), name='admission-register'),
]
