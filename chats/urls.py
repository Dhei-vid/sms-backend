from django.urls import path
from chats.views import ChatView, ChatDetailView, ChatPostView

urlpatterns = [
    path('', ChatView.as_view(), name='chat-list'),
    path('/send', ChatPostView.as_view(), name='chat-post'),
    path('/<str:chat_id>', ChatDetailView.as_view(), name='chat-detail')
]
