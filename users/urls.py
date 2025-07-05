from django.urls import path
from .views import UsersView, UserDetailView, BulkUsersAddView

urlpatterns = [
    path('', UsersView.as_view(), name='users-list'),
    # path('users/<int:user_id>', UserDetailView.as_view(), name='user-detail'),
    path('/<str:user_id>', UserDetailView.as_view(), name='user-detail'),
    path('/bulk/add', BulkUsersAddView.as_view(), name='bulk-users-add'),
]
