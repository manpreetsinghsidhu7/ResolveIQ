from django.urls import path
from . import views

urlpatterns = [
    path('categories/', views.categories_view, name='complaint_categories'),
    path('', views.complaint_list_create_view, name='complaint_list_create'),
    path('<str:identifier>/', views.complaint_detail_view, name='complaint_detail'),
    path('<str:identifier>/status/', views.complaint_update_status_view, name='complaint_update_status'),
    path('<str:identifier>/assign/', views.complaint_assign_view, name='complaint_assign'),
    path('<str:identifier>/priority/', views.complaint_override_priority_view, name='complaint_override_priority'),
    path('<str:identifier>/cancel/', views.complaint_cancel_view, name='complaint_cancel'),
    path('<str:identifier>/related/', views.complaint_related_view, name='complaint_related'),
]
