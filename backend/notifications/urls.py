from django.urls import path
from . import views

urlpatterns = [
    path('', views.notification_list_view, name='notification_list'),
    path('<int:notification_id>/read/', views.notification_mark_read_view, name='notification_read'),
    path('read-all/', views.notification_mark_all_read_view, name='notification_read_all'),
    path('verify/<str:identifier>/', views.complaint_verify_resolution_view, name='complaint_verify'),
    path('feedback/<str:identifier>/', views.complaint_feedback_view, name='complaint_feedback'),
    path('analytics/', views.analytics_overview_view, name='analytics_overview'),
    path('dashboard/', views.user_dashboard_view, name='user_dashboard'),
]
