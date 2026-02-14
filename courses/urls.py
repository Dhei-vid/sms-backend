from django.urls import path
from .views import (
    CoursesView,
    CourseDetailView,
    ContentSubmissionsView,
    ContentSubmissionDetailView,
    TeacherActivityView,
    TeacherActivityLogView,
    TeacherAdministrativeNoteView,
)

urlpatterns = [
    path('', CoursesView.as_view(), name='courses-list'),
    path('teacher-activity', TeacherActivityView.as_view(), name='teacher-activity'),
    path('teachers/<str:staff_id>/activity', TeacherActivityLogView.as_view(), name='teacher-activity-log'),
    path('teachers/<str:staff_id>/administrative-notes', TeacherAdministrativeNoteView.as_view(), name='teacher-administrative-notes'),
    path('content/submissions', ContentSubmissionsView.as_view(), name='content-submissions-list'),
    path('content/submissions/<str:submission_id>', ContentSubmissionDetailView.as_view(), name='content-submission-detail'),
    path('<str:course_id>', CourseDetailView.as_view(), name='course-detail'),
]
