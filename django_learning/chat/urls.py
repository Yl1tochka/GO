from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    path('', views.chat_list, name='list'),
    path('room/<int:room_id>/', views.chat_room, name='room'),
    path('start/<int:author_id>/', views.start_chat, name='start'),
    path('room/<int:room_id>/send/', views.send_message, name='send_message'),
    path('room/<int:room_id>/messages/', views.get_messages, name='get_messages'),
    path('unread/', views.get_unread_count, name='unread_count'),
]