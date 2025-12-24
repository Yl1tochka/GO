from django.utils.deprecation import MiddlewareMixin
from .models import UserActivity


class VisitorMiddleware(MiddlewareMixin):
    def process_request(self, request):
        # Получаем тему из cookies
        theme = request.COOKIES.get('theme', 'dark')
        request.theme = theme

        # Сохраняем cookies для рекомендаций
        viewed_posts = request.COOKIES.get('viewed_posts', '')
        request.viewed_posts = [int(x) for x in viewed_posts.split(',') if x.isdigit()]

        # Логируем активность авторизованных пользователей
        if request.user.is_authenticated:
            # Записываем активность (не для каждого запроса, а для важных действий)
            pass

    def process_response(self, request, response):
        return response