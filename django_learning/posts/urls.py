from django.urls import path
from . import views

app_name = 'posts'

urlpatterns = [
    path('', views.post_list, name='list'),
    path('create/', views.post_create, name='create'),
    path('favorites/', views.favorites_list, name='favorites'),
    path('tag/<slug:tag_slug>/', views.posts_by_tag, name='by_tag'),
    path('<slug:slug>/', views.post_detail, name='detail'),
    path('<slug:slug>/edit/', views.post_edit, name='edit'),
    path('<slug:slug>/delete/', views.post_delete, name='delete'),
    path('<slug:slug>/rate/', views.post_rate, name='rate'),
    path('<slug:slug>/favorite/', views.toggle_favorite, name='toggle_favorite'),
    path('<slug:slug>/comment/', views.add_comment, name='add_comment'),
]