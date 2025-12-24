from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    path('', views.analytics_dashboard, name='dashboard'),
    path('api/posts-stats/', views.posts_stats_api, name='posts_stats_api'),
    path('api/courses-stats/', views.courses_stats_api, name='courses_stats_api'),
]