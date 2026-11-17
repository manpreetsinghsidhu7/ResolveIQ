from django.urls import path
from . import views

urlpatterns = [
    path('csrf/', views.get_csrf_token, name='auth_csrf'),
    path('register/', views.register_view, name='auth_register'),
    path('login/', views.login_view, name='auth_login'),
    path('logout/', views.logout_view, name='auth_logout'),
    path('me/', views.me_view, name='auth_me'),
    path('profile/', views.update_profile_view, name='auth_profile'),
    path('users/', views.list_users_view, name='auth_users_list'),
    path('users/<int:user_id>/', views.update_user_role_view, name='auth_user_update'),
]
