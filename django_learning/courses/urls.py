from django.urls import path
from . import views

app_name = 'courses'

urlpatterns = [
    path('', views.course_list, name='list'),
    path('create/', views.course_create, name='create'),
    path('<slug:slug>/', views.course_detail, name='detail'),
    path('<slug:slug>/edit/', views.course_edit, name='edit'),
    path('<slug:slug>/delete/', views.course_delete, name='delete'),
    path('<slug:slug>/enroll/', views.course_enroll, name='enroll'),
    path('<slug:slug>/lesson/<int:lesson_order>/', views.lesson_detail, name='lesson'),
    path('<slug:slug>/complete-lesson/<int:lesson_id>/', views.complete_lesson, name='complete_lesson'),
    path('<slug:slug>/complete/', views.course_complete, name='complete'),
    path('<slug:slug>/rate/', views.course_rate, name='rate'),
]