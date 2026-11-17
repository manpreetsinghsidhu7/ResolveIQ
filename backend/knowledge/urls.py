from django.urls import path
from . import views

urlpatterns = [
    path('', views.article_list_create_view, name='kb_list_create'),
    path('suggest/', views.article_suggest_view, name='kb_suggest'),
    path('<int:article_id>/', views.article_detail_view, name='kb_detail'),
    path('<int:article_id>/update/', views.article_update_view, name='kb_update'),
    path('<int:article_id>/delete/', views.article_delete_view, name='kb_delete'),
]
