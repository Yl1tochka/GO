from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.core.exceptions import PermissionDenied


def role_required(*roles):
    """Декоратор для проверки роли пользователя"""

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.error(request, 'Необходимо войти в систему')
                return redirect('accounts:login')

            if request.user.role not in roles:
                messages.error(request, 'У вас нет доступа к этой странице')
                raise PermissionDenied

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def superuser_required(view_func):
    """Декоратор для проверки прав суперпользователя"""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'Необходимо войти в систему')
            return redirect('accounts:login')

        if request.user.role != 'superuser':
            messages.error(request, 'Только суперпользователь имеет доступ')
            raise PermissionDenied

        return view_func(request, *args, **kwargs)

    return wrapper


def admin_required(view_func):
    """Декоратор для проверки прав администратора"""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'Необходимо войти в систему')
            return redirect('accounts:login')

        if request.user.role not in ['superuser', 'admin']:
            messages.error(request, 'Требуются права администратора')
            raise PermissionDenied

        return view_func(request, *args, **kwargs)

    return wrapper


def authenticated_required(view_func):
    """Декоратор для проверки авторизации (не гость)"""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'Необходимо войти в систему')
            return redirect('accounts:login')

        return view_func(request, *args, **kwargs)

    return wrapper