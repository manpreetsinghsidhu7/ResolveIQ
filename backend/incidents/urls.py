from django.urls import path
from . import views

urlpatterns = [
    path('', views.incident_list_create_view, name='incident_list_create'),
    path('<str:identifier>/', views.incident_detail_view, name='incident_detail'),
    path('<int:incident_id>/update/', views.incident_update_view, name='incident_update'),
    path('<int:incident_id>/link/', views.incident_link_complaint_view, name='incident_link'),
    path('<int:incident_id>/suggest/', views.incident_suggest_view, name='incident_suggest'),
]
