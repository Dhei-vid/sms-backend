from django.urls import path
from chats.views import ChatView, ChatDetailView, EmbeddingView

urlpatterns = [
    path('', ChatView.as_view(), name='users-list'),
    path('<str:user_id>', ChatDetailView.as_view(), name='user-detail'),
    path('embeddings', EmbeddingView.as_view(), name='users-embeddings')
]