def theme_processor(request):
    """Контекстный процессор для темы"""
    theme = 'dark'  # по умолчанию темная тема

    if hasattr(request, 'user') and request.user.is_authenticated:
        theme = request.user.theme
    elif hasattr(request, 'COOKIES'):
        theme = request.COOKIES.get('theme', 'dark')

    return {'current_theme': theme}