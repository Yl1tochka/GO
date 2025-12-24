from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Count, Avg, Sum
from django.db.models.functions import TruncDate
from posts.models import Post, PostRating, Favorite
from courses.models import Course, CourseEnrollment, CourseRating
from datetime import datetime, timedelta


@login_required
def analytics_dashboard(request):
    user = request.user

    # Статистика постов
    posts = Post.objects.filter(author=user)
    posts_stats = {
        'total': posts.count(),
        'total_views': posts.aggregate(Sum('views_count'))['views_count__sum'] or 0,
        'avg_rating': PostRating.objects.filter(post__author=user).aggregate(
            Avg('value')
        )['value__avg'] or 0,
        'total_favorites': Favorite.objects.filter(post__author=user).count(),
    }

    # Статистика курсов
    courses = Course.objects.filter(author=user)
    courses_stats = {
        'total': courses.count(),
        'total_students': CourseEnrollment.objects.filter(
            course__author=user
        ).count(),
        'avg_rating': CourseRating.objects.filter(course__author=user).aggregate(
            Avg('value')
        )['value__avg'] or 0,
        'completed_count': CourseEnrollment.objects.filter(
            course__author=user,
            is_completed=True
        ).count(),
    }

    # Популярные посты
    popular_posts = posts.annotate(
        rating=Avg('ratings__value'),
        favorites_count=Count('favorites')
    ).order_by('-views_count')[:5]

    # Популярные курсы
    popular_courses = courses.annotate(
        rating=Avg('ratings__value'),
        students_count=Count('enrollments')
    ).order_by('-students_count')[:5]

    context = {
        'posts_stats': posts_stats,
        'courses_stats': courses_stats,
        'popular_posts': popular_posts,
        'popular_courses': popular_courses,
    }
    return render(request, 'analytics/dashboard.html', context)


@login_required
def posts_stats_api(request):
    user = request.user
    days = int(request.GET.get('days', 30))

    start_date = datetime.now() - timedelta(days=days)

    # Просмотры по дням
    posts = Post.objects.filter(author=user)

    # Получаем данные для графика
    data = {
        'labels': [],
        'views': [],
        'ratings': [],
    }

    for i in range(days):
        date = start_date + timedelta(days=i)
        data['labels'].append(date.strftime('%d.%m'))
        # Здесь можно добавить более детальную статистику
        data['views'].append(0)
        data['ratings'].append(0)

    return JsonResponse(data)


@login_required
def courses_stats_api(request):
    user = request.user
    days = int(request.GET.get('days', 30))

    start_date = datetime.now() - timedelta(days=days)

    data = {
        'labels': [],
        'enrollments': [],
        'completions': [],
    }

    for i in range(days):
        date = start_date + timedelta(days=i)
        data['labels'].append(date.strftime('%d.%m'))
        data['enrollments'].append(0)
        data['completions'].append(0)

    return JsonResponse(data)