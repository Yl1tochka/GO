from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/<str:nickname>/', views.user_profile_view, name='user_profile'),
    path('settings/', views.settings_view, name='settings'),
    path('apply-admin/', views.admin_application_view, name='apply_admin'),
    path('change-theme/', views.change_theme_view, name='change_theme'),
]