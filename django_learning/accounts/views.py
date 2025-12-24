from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from .forms import (UserRegistrationForm, CustomLoginForm, AdminApplicationForm,
                    UserUpdateForm, ThemeForm)
from .models import CustomUser, AdminApplication
from posts.models import Post, Favorite
from courses.models import Course, CourseEnrollment


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Регистрация прошла успешно!')
            return redirect('home')
    else:
        form = UserRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if not user.is_approved and user.role == 'admin':
                messages.error(request, 'Ваша заявка еще не одобрена')
                return redirect('accounts:login')
            login(request, user)
            messages.success(request, f'Добро пожаловать, {user.nickname}!')

            # Установка cookies
            response = redirect('home')
            response.set_cookie('theme', user.theme, max_age=60 * 60 * 24 * 365)
            return response
    else:
        form = CustomLoginForm()

    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'Вы вышли из системы')
    return redirect('home')


@login_required
def profile_view(request):
    user = request.user
    posts = Post.objects.filter(author=user).order_by('-created_at')
    courses = Course.objects.filter(author=user).order_by('-created_at')
    favorites = Favorite.objects.filter(user=user).select_related('post')
    enrollments = CourseEnrollment.objects.filter(user=user).select_related('course')

    context = {
        'profile_user': user,
        'posts': posts,
        'courses': courses,
        'favorites': favorites,
        'enrollments': enrollments,
        'is_own_profile': True,
    }
    return render(request, 'accounts/profile.html', context)


def user_profile_view(request, nickname):
    profile_user = get_object_or_404(CustomUser, nickname=nickname)
    posts = Post.objects.filter(author=profile_user, is_published=True).order_by('-created_at')
    courses = Course.objects.filter(author=profile_user, is_published=True).order_by('-created_at')

    is_own_profile = request.user.is_authenticated and request.user == profile_user

    context = {
        'profile_user': profile_user,
        'posts': posts,
        'courses': courses,
        'is_own_profile': is_own_profile,
    }
    return render(request, 'accounts/profile.html', context)


@login_required
def settings_view(request):
    if request.method == 'POST':
        form = UserUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Настройки обновлены')
            return redirect('accounts:settings')
    else:
        form = UserUpdateForm(instance=request.user)

    return render(request, 'accounts/user_settings.html', {'form': form})


def admin_application_view(request):
    if request.user.is_authenticated:
        messages.info(request, 'Вы уже авторизованы')
        return redirect('home')

    if request.method == 'POST':
        form = AdminApplicationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request,
                             'Ваша заявка отправлена! Ожидайте рассмотрения суперпользователем.')
            return redirect('home')
    else:
        form = AdminApplicationForm()

    return render(request, 'accounts/admin_application.html', {'form': form})


@login_required
def change_theme_view(request):
    if request.method == 'POST':
        theme = request.POST.get('theme', 'dark')
        request.user.theme = theme
        request.user.save()

        response = JsonResponse({'status': 'success', 'theme': theme})
        response.set_cookie('theme', theme, max_age=60 * 60 * 24 * 365)
        return response

    return JsonResponse({'status': 'error'}, status=400)


@login_required
def settings_view(request):
    """Страница настроек пользователя"""
    user = request.user

    if request.method == 'POST':
        # Обновление профиля
        if 'update_profile' in request.POST:
            user.first_name = request.POST.get('first_name', user.first_name)
            user.last_name = request.POST.get('last_name', user.last_name)
            user.patronymic = request.POST.get('patronymic', user.patronymic)
            user.bio = request.POST.get('bio', user.bio)

            # Проверка и обновление никнейма
            new_nickname = request.POST.get('nickname', user.nickname)
            if new_nickname != user.nickname:
                if CustomUser.objects.filter(nickname=new_nickname).exclude(pk=user.pk).exists():
                    messages.error(request, 'Этот никнейм уже занят')
                else:
                    user.nickname = new_nickname

            # Возраст
            age = request.POST.get('age')
            if age:
                try:
                    user.age = int(age)
                except ValueError:
                    pass

            # Аватар
            if request.POST.get('remove_avatar'):
                user.avatar = None
            elif request.FILES.get('avatar'):
                user.avatar = request.FILES.get('avatar')

            user.save()
            messages.success(request, 'Профиль успешно обновлён')

        # Смена пароля
        elif 'change_password' in request.POST:
            current_password = request.POST.get('current_password')
            new_password = request.POST.get('new_password')
            confirm_password = request.POST.get('confirm_password')

            if not user.check_password(current_password):
                messages.error(request, 'Неверный текущий пароль')
            elif new_password != confirm_password:
                messages.error(request, 'Пароли не совпадают')
            elif len(new_password) < 8:
                messages.error(request, 'Пароль должен содержать минимум 8 символов')
            else:
                user.set_password(new_password)
                user.save()
                # Обновляем сессию чтобы не разлогинить
                from django.contrib.auth import update_session_auth_hash
                update_session_auth_hash(request, user)
                messages.success(request, 'Пароль успешно изменён')

        # Настройки уведомлений
        elif 'update_notifications' in request.POST:
            # Здесь можно добавить поля в модель пользователя для уведомлений
            messages.success(request, 'Настройки уведомлений сохранены')

        # Выход со всех устройств
        elif 'logout_all' in request.POST:
            from django.contrib.sessions.models import Session
            from django.utils import timezone

            # Удаляем все сессии кроме текущей
            current_session_key = request.session.session_key
            Session.objects.filter(expire_date__gte=timezone.now()).exclude(
                session_key=current_session_key
            ).delete()

            messages.success(request, 'Вы вышли со всех других устройств')

        # Удаление аккаунта
        elif 'delete_account' in request.POST:
            confirm_password = request.POST.get('confirm_password')
            confirm_text = request.POST.get('confirm_text')

            if not user.check_password(confirm_password):
                messages.error(request, 'Неверный пароль')
            elif confirm_text != 'УДАЛИТЬ':
                messages.error(request, 'Неверное подтверждение')
            else:
                # Выходим и удаляем
                from django.contrib.auth import logout
                logout(request)
                user.delete()
                messages.success(request, 'Аккаунт успешно удалён')
                return redirect('home')

        return redirect('accounts:settings')

    return render(request, 'accounts/user_settings.html')