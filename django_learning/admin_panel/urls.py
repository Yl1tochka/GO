from django.urls import path
from . import views

app_name = 'admin_panel'

urlpatterns = [
    # Главная панель
    path('', views.dashboard, name='dashboard'),

    # Управление пользователями
    path('users/', views.users_list, name='users_list'),
    path('users/create/', views.user_create, name='user_create'),
    path('users/<int:pk>/edit/', views.user_edit, name='user_edit'),
    path('users/<int:pk>/delete/', views.user_delete, name='user_delete'),

    # Заявки на администратора
    path('applications/', views.applications_list, name='applications'),
    path('applications/<int:pk>/approve/', views.application_approve, name='application_approve'),
    path('applications/<int:pk>/reject/', views.application_reject, name='application_reject'),

    # Управление постами
    path('posts/', views.posts_manage, name='posts_manage'),
    path('posts/<int:pk>/toggle/', views.post_toggle, name='post_toggle'),
    path('posts/<int:pk>/delete/', views.post_delete, name='post_delete'),

    # Управление курсами
    path('courses/', views.courses_manage, name='courses_manage'),
    path('courses/<int:pk>/toggle/', views.course_toggle, name='course_toggle'),
    path('courses/<int:pk>/delete/', views.course_delete, name='course_delete'),

    # Тикеты поддержки
    path('tickets/', views.tickets_manage, name='tickets_manage'),
    path('tickets/<int:pk>/assign/', views.ticket_assign, name='ticket_assign'),
    path('tickets/<int:pk>/status/', views.ticket_status, name='ticket_status'),
]