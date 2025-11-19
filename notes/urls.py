from django.urls import path
from .views import NotesView, NoteDetailView

urlpatterns = [
    path('', NotesView.as_view(), name='notes-list'),
    path('/<str:note_id>', NoteDetailView.as_view(), name='note-detail'),
]
