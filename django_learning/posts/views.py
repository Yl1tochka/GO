from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Avg, Count, Q
from django.core.paginator import Paginator
from .models import Post, Tag, PostRating, Favorite, Comment
from .forms import PostForm, CommentForm, PostFilterForm
from accounts.decorators import authenticated_required


def post_list(request):
    """Список постов с фильтрацией и сортировкой"""

    # Базовый queryset
    posts = Post.objects.filter(is_published=True).annotate(
        avg_rating=Avg('ratings__value'),
        ratings_count=Count('ratings')
    )

    # Получаем параметры из GET запроса
    search = request.GET.get('search', '').strip()
    difficulty = request.GET.get('difficulty', '').strip()
    tag_id = request.GET.get('tag', '').strip()
    sort = request.GET.get('sort', '').strip()

    # Поиск
    if search:
        posts = posts.filter(
            Q(title__icontains=search) |
            Q(content__icontains=search) |
            Q(excerpt__icontains=search)
        )

    # Фильтр по сложности
    if difficulty:
        posts = posts.filter(difficulty=difficulty)

    # Фильтр по тегу
    if tag_id:
        try:
            posts = posts.filter(tags__id=int(tag_id))
        except (ValueError, TypeError):
            pass

    # Сортировка - ВАЖНО: всегда проверяем на пустую строку
    if sort == '-rating':
        posts = posts.order_by('-avg_rating', '-created_at')
    elif sort == 'rating':
        posts = posts.order_by('avg_rating', 'created_at')
    elif sort == '-views_count':
        posts = posts.order_by('-views_count', '-created_at')
    elif sort == 'created_at':
        posts = posts.order_by('created_at')
    else:
        # По умолчанию - новые первые
        posts = posts.order_by('-created_at')

    # Пагинация
    paginator = Paginator(posts, 12)
    page = request.GET.get('page')
    posts = paginator.get_page(page)

    # Популярные теги
    popular_tags = Tag.objects.annotate(
        post_count=Count('posts')
    ).filter(post_count__gt=0).order_by('-post_count')[:10]

    # Форма для шаблона
    form = PostFilterForm(initial={
        'search': search,
        'difficulty': difficulty,
        'tag': tag_id,
        'sort': sort if sort else '-created_at',
    })

    context = {
        'posts': posts,
        'form': form,
        'popular_tags': popular_tags,
    }
    return render(request, 'posts/post_list.html', context)


def post_detail(request, slug):
    """Детальная страница поста"""
    post = get_object_or_404(Post, slug=slug, is_published=True)

    # Увеличиваем счетчик просмотров
    Post.objects.filter(pk=post.pk).update(views_count=post.views_count + 1)

    # Сохраняем для рекомендаций
    if request.user.is_authenticated:
        tags = list(post.tags.values_list('name', flat=True))
        user = request.user
        viewed_tags = user.viewed_tags or []
        for tag in tags:
            if tag not in viewed_tags:
                viewed_tags.append(tag)
        user.viewed_tags = viewed_tags[-50:]
        user.save(update_fields=['viewed_tags'])

    # Проверяем оценку пользователя
    user_rating = None
    is_favorite = False
    if request.user.is_authenticated:
        rating = PostRating.objects.filter(post=post, user=request.user).first()
        user_rating = rating.value if rating else None
        is_favorite = Favorite.objects.filter(post=post, user=request.user).exists()

    # Комментарии
    comments = post.comments.filter(parent=None).prefetch_related('replies', 'author')
    comment_form = CommentForm()

    # Похожие посты
    post_tags = post.tags.all()
    if post_tags.exists():
        similar_posts = Post.objects.filter(
            tags__in=post_tags,
            is_published=True
        ).exclude(pk=post.pk).distinct().order_by('-created_at')[:4]
    else:
        similar_posts = Post.objects.filter(
            is_published=True
        ).exclude(pk=post.pk).order_by('-created_at')[:4]

    context = {
        'post': post,
        'user_rating': user_rating,
        'is_favorite': is_favorite,
        'comments': comments,
        'comment_form': comment_form,
        'similar_posts': similar_posts,
    }
    return render(request, 'posts/post_detail.html', context)


@authenticated_required
def post_create(request):
    """Создание поста"""
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()

            # Обработка тегов
            tags_input = form.cleaned_data.get('tags_input', '')
            if tags_input:
                save_tags(post, tags_input)

            messages.success(request, 'Пост успешно создан!')
            return redirect('posts:detail', slug=post.slug)
    else:
        form = PostForm()

    return render(request, 'posts/post_create.html', {'form': form})


@login_required
def post_edit(request, slug):
    """Редактирование поста"""
    post = get_object_or_404(Post, slug=slug)

    # Проверка прав
    if post.author != request.user and not request.user.is_admin_role():
        messages.error(request, 'У вас нет прав на редактирование этого поста')
        return redirect('posts:detail', slug=slug)

    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            post = form.save()

            # Обработка тегов
            tags_input = form.cleaned_data.get('tags_input', '')
            save_tags(post, tags_input)

            messages.success(request, 'Пост обновлен!')
            return redirect('posts:detail', slug=post.slug)
    else:
        form = PostForm(instance=post)
        # Заполняем теги
        form.fields['tags_input'].initial = ', '.join(
            post.tags.values_list('name', flat=True)
        )

    return render(request, 'posts/post_edit.html', {'form': form, 'post': post})


def save_tags(post, tags_input):
    """Вспомогательная функция для сохранения тегов"""
    from django.utils.text import slugify

    post.tags.clear()

    if not tags_input:
        return

    tag_names = [t.strip().lower() for t in tags_input.split(',') if t.strip()]

    for tag_name in tag_names:
        # Создаем slug
        tag_slug = slugify(tag_name)
        if not tag_slug:
            tag_slug = tag_name.replace(' ', '-').lower()

        tag, created = Tag.objects.get_or_create(
            slug=tag_slug,
            defaults={'name': tag_name}
        )
        post.tags.add(tag)


@login_required
def post_delete(request, slug):
    """Удаление поста"""
    post = get_object_or_404(Post, slug=slug)

    if post.author != request.user and not request.user.is_admin_role():
        messages.error(request, 'У вас нет прав на удаление этого поста')
        return redirect('posts:detail', slug=slug)

    if request.method == 'POST':
        post.delete()
        messages.success(request, 'Пост удален')
        return redirect('posts:list')

    return render(request, 'posts/post_delete_confirm.html', {'post': post})


@login_required
def post_rate(request, slug):
    """Оценка поста (AJAX)"""
    if request.method == 'POST':
        post = get_object_or_404(Post, slug=slug)

        try:
            value = int(request.POST.get('value', 0))
        except (ValueError, TypeError):
            return JsonResponse({'status': 'error', 'message': 'Invalid value'}, status=400)

        if 1 <= value <= 5:
            PostRating.objects.update_or_create(
                post=post,
                user=request.user,
                defaults={'value': value}
            )

            new_rating = post.get_rating()
            return JsonResponse({
                'status': 'success',
                'rating': round(new_rating, 1),
                'count': post.get_rating_count()
            })

    return JsonResponse({'status': 'error'}, status=400)


@login_required
def toggle_favorite(request, slug):
    """Добавление/удаление из избранного (AJAX)"""
    if request.method == 'POST':
        post = get_object_or_404(Post, slug=slug)
        favorite, created = Favorite.objects.get_or_create(
            post=post,
            user=request.user
        )

        if not created:
            favorite.delete()
            is_favorite = False
        else:
            is_favorite = True

        return JsonResponse({
            'status': 'success',
            'is_favorite': is_favorite,
            'count': post.get_favorites_count()
        })

    return JsonResponse({'status': 'error'}, status=400)


@login_required
def add_comment(request, slug):
    """Добавление комментария"""
    post = get_object_or_404(Post, slug=slug)

    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user

            parent_id = request.POST.get('parent_id')
            if parent_id:
                try:
                    comment.parent = Comment.objects.get(pk=int(parent_id))
                except (Comment.DoesNotExist, ValueError, TypeError):
                    pass

            comment.save()
            messages.success(request, 'Комментарий добавлен')

    return redirect('posts:detail', slug=slug)


@login_required
def favorites_list(request):
    """Список избранных постов"""
    favorites = Favorite.objects.filter(
        user=request.user
    ).select_related('post', 'post__author').order_by('-created_at')

    return render(request, 'posts/favorites.html', {'favorites': favorites})


def posts_by_tag(request, tag_slug):
    """Посты по тегу"""
    tag = get_object_or_404(Tag, slug=tag_slug)

    posts = Post.objects.filter(
        tags=tag,
        is_published=True
    ).annotate(
        avg_rating=Avg('ratings__value')
    ).order_by('-created_at')

    paginator = Paginator(posts, 12)
    page = request.GET.get('page')
    posts = paginator.get_page(page)

    context = {
        'posts': posts,
        'current_tag': tag,
        'form': PostFilterForm(),
        'popular_tags': Tag.objects.annotate(post_count=Count('posts')).order_by('-post_count')[:10],
    }
    return render(request, 'posts/post_list.html', context)