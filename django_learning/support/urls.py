from django.urls import path
from . import views

app_name = 'support'

urlpatterns = [
    path('', views.ticket_create, name='create'),
    path('tickets/', views.ticket_list, name='list'),
    path('ticket/<int:pk>/', views.ticket_detail, name='detail'),
    path('ticket/<int:pk>/close/', views.ticket_close, name='close'),
]