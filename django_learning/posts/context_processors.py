from django.db.models import Avg, Count
from .models import Post


def recommendations_processor(request):
    """Контекстный процессор для рекомендаций"""
    recommendations = []

    if hasattr(request, 'user') and request.user.is_authenticated:
        user = request.user
        viewed_tags = user.viewed_tags or []

        if viewed_tags:
            # Получаем посты с похожими тегами
            recommendations = Post.objects.filter(
                tags__name__in=viewed_tags,
                is_published=True
            ).exclude(
                author=user
            ).annotate(
                rating=Avg('ratings__value'),
                tag_match_count=Count('tags')
            ).order_by('-tag_match_count', '-rating')[:5]

    return {'recommendations': recommendations}