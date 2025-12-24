from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView

class HomeView(TemplateView):
    template_name = 'home.html'

urlpatterns = [
    path('django-admin/', admin.site.urls),
    path('', HomeView.as_view(), name='home'),
    path('accounts/', include('accounts.urls')),
    path('posts/', include('posts.urls')),
    path('courses/', include('courses.urls')),
    path('chat/', include('chat.urls')),
    path('support/', include('support.urls')),
    path('panel/', include('admin_panel.urls')),
    path('analytics/', include('analytics.urls')),
    path('ckeditor/', include('ckeditor_uploader.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)