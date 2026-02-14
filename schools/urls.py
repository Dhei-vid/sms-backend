from django.urls import path
from .views import (
    SchoolsView,
    SchoolDetailView,
    SchoolApplicationConfigView,
    SchoolSettingsDashboardView,
    SchoolRoleTemplateModulesView,
    SchoolRoleTemplatesListView,
    SchoolRoleTemplateDetailView,
)

urlpatterns = [
    path('', SchoolsView.as_view(), name='schools-list'),
    path('<str:school_id>/application-config', SchoolApplicationConfigView.as_view(), name='school-application-config'),
    path('<str:school_id>/settings-dashboard', SchoolSettingsDashboardView.as_view(), name='school-settings-dashboard'),
    path('<str:school_id>/role-template-modules', SchoolRoleTemplateModulesView.as_view(), name='school-role-template-modules'),
    path('<str:school_id>/role-templates', SchoolRoleTemplatesListView.as_view(), name='school-role-templates-list'),
    path('<str:school_id>/role-templates/<str:template_id>', SchoolRoleTemplateDetailView.as_view(), name='school-role-template-detail'),
    path('<str:school_id>', SchoolDetailView.as_view(), name='school-detail'),
]
