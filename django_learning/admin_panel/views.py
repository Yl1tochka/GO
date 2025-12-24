from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.hashers import make_password
from django.core.paginator import Paginator
from django.db.models import Q, Count, Avg
from django.utils import timezone
from accounts.models import CustomUser, AdminApplication
from accounts.decorators import admin_required, superuser_required
from posts.models import Post
from courses.models import Course, CourseEnrollment
from support.models import SupportTicket, TicketResponse


@admin_required
def dashboard(request):
    """Главная страница админ-панели"""

    # Статистика
    stats = {
        'users_count': CustomUser.objects.count(),
        'posts_count': Post.objects.count(),
        'courses_count': Course.objects.count(),
        'tickets_count': SupportTicket.objects.filter(status='open').count(),
    }

    # Последние пользователи
    recent_users = CustomUser.objects.order_by('-created_at')[:5]

    # Последние посты
    recent_posts = Post.objects.order_by('-created_at')[:5]

    # Заявки на рассмотрении (только для суперпользователей)
    pending_applications = None
    if request.user.role == 'superuser':
        pending_applications = AdminApplication.objects.filter(
            status='pending'
        ).count()

    context = {
        'stats': stats,
        'recent_users': recent_users,
        'recent_posts': recent_posts,
        'pending_applications': pending_applications,
    }
    return render(request, 'admin_panel/dashboard.html', context)


@admin_required
def users_list(request):
    """Список пользователей"""
    users = CustomUser.objects.all().order_by('-created_at')

    # Поиск
    search = request.GET.get('search', '').strip()
    if search:
        users = users.filter(
            Q(email__icontains=search) |
            Q(nickname__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search)
        )

    # Фильтр по роли
    role = request.GET.get('role', '').strip()
    if role:
        users = users.filter(role=role)

    paginator = Paginator(users, 20)
    page = request.GET.get('page')
    users = paginator.get_page(page)

    return render(request, 'admin_panel/users_list.html', {'users': users})


@superuser_required
def user_create(request):
    """Создание пользователя (только суперпользователь)"""
    from accounts.forms import SuperuserCreationForm

    if request.method == 'POST':
        form = SuperuserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Пользователь успешно создан')
            return redirect('admin_panel:users_list')
    else:
        form = SuperuserCreationForm()

    return render(request, 'admin_panel/user_create.html', {'form': form})


@admin_required
def user_edit(request, pk):
    """Редактирование пользователя"""
    user = get_object_or_404(CustomUser, pk=pk)

    # Только суперпользователь может редактировать других суперпользователей
    if user.role == 'superuser' and request.user.role != 'superuser':
        messages.error(request, 'У вас нет прав на редактирование суперпользователей')
        return redirect('admin_panel:users_list')

    if request.method == 'POST':
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.patronymic = request.POST.get('patronymic', user.patronymic)

        age = request.POST.get('age')
        if age:
            try:
                user.age = int(age)
            except ValueError:
                pass

        # Только суперпользователь может менять роли
        if request.user.role == 'superuser':
            new_role = request.POST.get('role')
            if new_role in dict(CustomUser.UserRole.choices):
                user.role = new_role
                if new_role == 'superuser':
                    user.is_superuser = True
                    user.is_staff = True
                elif new_role == 'admin':
                    user.is_staff = True
                    user.is_superuser = False
                else:
                    user.is_staff = False
                    user.is_superuser = False

        user.is_approved = request.POST.get('is_approved') == 'on'
        user.save()

        messages.success(request, 'Пользователь обновлен')
        return redirect('admin_panel:users_list')

    return render(request, 'admin_panel/user_edit.html', {'edit_user': user})


@superuser_required
def user_delete(request, pk):
    """Удаление пользователя"""
    user = get_object_or_404(CustomUser, pk=pk)

    if user == request.user:
        messages.error(request, 'Вы не можете удалить свой аккаунт')
        return redirect('admin_panel:users_list')

    if request.method == 'POST':
        nickname = user.nickname
        user.delete()
        messages.success(request, f'Пользователь {nickname} удален')
        return redirect('admin_panel:users_list')

    return render(request, 'admin_panel/user_delete_confirm.html', {'delete_user': user})


@superuser_required
def applications_list(request):
    """Список заявок на администратора"""
    applications = AdminApplication.objects.all().order_by('-created_at')

    status = request.GET.get('status', 'pending')
    if status:
        applications = applications.filter(status=status)

    return render(request, 'admin_panel/applications.html', {
        'applications': applications,
        'current_status': status
    })


@superuser_required
def application_approve(request, pk):
    """Одобрение заявки на администратора"""
    application = get_object_or_404(AdminApplication, pk=pk, status='pending')

    if request.method == 'POST':
        # Создаем пользователя
        user = CustomUser.objects.create(
            email=application.email,
            username=application.email,
            first_name=application.first_name,
            last_name=application.last_name,
            patronymic=application.patronymic,
            nickname=application.nickname,
            age=application.age,
            password=application.password,  # Уже хэширован
            role=CustomUser.UserRole.ADMIN,
            is_staff=True,
            is_approved=True,
        )

        # Обновляем заявку
        application.status = 'approved'
        application.reviewed_by = request.user
        application.review_comment = request.POST.get('comment', '')
        application.save()

        messages.success(request, f'Заявка одобрена. Пользователь {user.nickname} создан.')
        return redirect('admin_panel:applications')

    return render(request, 'admin_panel/application_approve.html', {'application': application})


@superuser_required
def application_reject(request, pk):
    """Отклонение заявки"""
    application = get_object_or_404(AdminApplication, pk=pk, status='pending')

    if request.method == 'POST':
        application.status = 'rejected'
        application.reviewed_by = request.user
        application.review_comment = request.POST.get('comment', '')
        application.save()

        messages.success(request, 'Заявка отклонена')
        return redirect('admin_panel:applications')

    return render(request, 'admin_panel/application_reject.html', {'application': application})


@admin_required
def posts_manage(request):
    """Управление постами"""
    posts = Post.objects.all().select_related('author').order_by('-created_at')

    search = request.GET.get('search', '').strip()
    if search:
        posts = posts.filter(
            Q(title__icontains=search) |
            Q(author__nickname__icontains=search)
        )

    published = request.GET.get('published', '').strip()
    if published == 'yes':
        posts = posts.filter(is_published=True)
    elif published == 'no':
        posts = posts.filter(is_published=False)

    paginator = Paginator(posts, 20)
    page = request.GET.get('page')
    posts = paginator.get_page(page)

    return render(request, 'admin_panel/posts_manage.html', {'posts': posts})


@admin_required
def post_toggle(request, pk):
    """Переключить публикацию поста"""
    post = get_object_or_404(Post, pk=pk)
    post.is_published = not post.is_published
    post.save()

    status = 'опубликован' if post.is_published else 'скрыт'
    messages.success(request, f'Пост "{post.title}" {status}')

    return redirect('admin_panel:posts_manage')


@admin_required
def post_delete(request, pk):
    """Удаление поста"""
    post = get_object_or_404(Post, pk=pk)

    if request.method == 'POST':
        title = post.title
        post.delete()
        messages.success(request, f'Пост "{title}" удален')
        return redirect('admin_panel:posts_manage')

    return render(request, 'admin_panel/post_delete_confirm.html', {'post': post})


@admin_required
def courses_manage(request):
    """Управление курсами"""
    courses = Course.objects.all().select_related('author').annotate(
        students_count=Count('enrollments'),
        avg_rating=Avg('ratings__value')
    )

    # Статистика
    total_courses = Course.objects.count()
    published_courses = Course.objects.filter(is_published=True).count()
    draft_courses = Course.objects.filter(is_published=False).count()
    total_enrollments = CourseEnrollment.objects.count()

    # Поиск
    search = request.GET.get('search', '').strip()
    if search:
        courses = courses.filter(
            Q(title__icontains=search) |
            Q(author__nickname__icontains=search)
        )

    # Фильтр по сложности
    difficulty = request.GET.get('difficulty', '').strip()
    if difficulty:
        courses = courses.filter(difficulty=difficulty)

    # Фильтр по статусу
    status = request.GET.get('status', '').strip()
    if status == 'published':
        courses = courses.filter(is_published=True)
    elif status == 'draft':
        courses = courses.filter(is_published=False)

    # Сортировка
    sort = request.GET.get('sort', '-created_at').strip()
    if sort == '-students':
        courses = courses.order_by('-students_count')
    elif sort == 'title':
        courses = courses.order_by('title')
    elif sort == 'created_at':
        courses = courses.order_by('created_at')
    else:
        courses = courses.order_by('-created_at')

    paginator = Paginator(courses, 20)
    page = request.GET.get('page')
    courses = paginator.get_page(page)

    context = {
        'courses': courses,
        'total_courses': total_courses,
        'published_courses': published_courses,
        'draft_courses': draft_courses,
        'total_enrollments': total_enrollments,
    }
    return render(request, 'admin_panel/courses_manage.html', context)


@admin_required
def course_toggle(request, pk):
    """Переключить публикацию курса"""
    course = get_object_or_404(Course, pk=pk)
    course.is_published = not course.is_published
    course.save()

    status = 'опубликован' if course.is_published else 'скрыт'
    messages.success(request, f'Курс "{course.title}" {status}')

    return redirect('admin_panel:courses_manage')


@admin_required
def course_delete(request, pk):
    """Удаление курса"""
    course = get_object_or_404(Course, pk=pk)

    if request.method == 'POST':
        title = course.title
        course.delete()
        messages.success(request, f'Курс "{title}" удален')
        return redirect('admin_panel:courses_manage')

    return render(request, 'admin_panel/course_delete_confirm.html', {'course': course})


@admin_required
def tickets_manage(request):
    """Управление тикетами"""
    tickets = SupportTicket.objects.all().select_related(
        'user', 'assigned_to'
    ).prefetch_related('responses')

    # Статистика
    stats = {
        'total': SupportTicket.objects.count(),
        'open': SupportTicket.objects.filter(status='open').count(),
        'in_progress': SupportTicket.objects.filter(status='in_progress').count(),
        'resolved': SupportTicket.objects.filter(status='resolved').count(),
    }

    # Поиск
    search = request.GET.get('search', '').strip()
    if search:
        tickets = tickets.filter(
            Q(subject__icontains=search) |
            Q(description__icontains=search) |
            Q(email__icontains=search)
        )

    # Фильтр по статусу
    status = request.GET.get('status', '').strip()
    if status:
        tickets = tickets.filter(status=status)

    # Фильтр по приоритету
    priority = request.GET.get('priority', '').strip()
    if priority:
        tickets = tickets.filter(priority=priority)

    # Фильтр по назначению
    assigned = request.GET.get('assigned', '').strip()
    if assigned == 'unassigned':
        tickets = tickets.filter(assigned_to__isnull=True)
    elif assigned == 'mine':
        tickets = tickets.filter(assigned_to=request.user)

    tickets = tickets.order_by('-created_at')

    paginator = Paginator(tickets, 20)
    page = request.GET.get('page')
    tickets = paginator.get_page(page)

    context = {
        'tickets': tickets,
        'stats': stats,
    }
    return render(request, 'admin_panel/tickets_manage.html', context)


@admin_required
def ticket_assign(request, pk):
    """Назначить тикет на себя"""
    ticket = get_object_or_404(SupportTicket, pk=pk)

    if request.method == 'POST':
        ticket.assigned_to = request.user
        if ticket.status == 'open':
            ticket.status = 'in_progress'
        ticket.save()

        # Добавляем системное сообщение
        TicketResponse.objects.create(
            ticket=ticket,
            author=request.user,
            content=f'Тикет взят в работу.',
            is_staff_response=True
        )

        messages.success(request, f'Тикет #{pk} назначен на вас')

    return redirect('support:detail', pk=pk)


@admin_required
def ticket_status(request, pk):
    """Изменить статус тикета"""
    ticket = get_object_or_404(SupportTicket, pk=pk)

    if request.method == 'POST':
        new_status = request.POST.get('new_status')
        comment = request.POST.get('status_comment', '').strip()

        if new_status in dict(SupportTicket.Status.choices):
            old_status = ticket.get_status_display()
            ticket.status = new_status

            if new_status == 'resolved':
                ticket.resolved_at = timezone.now()

            ticket.save()

            # Добавляем комментарий об изменении статуса
            status_message = f'Статус изменён: {old_status} → {ticket.get_status_display()}'
            if comment:
                status_message += f'\n\nКомментарий: {comment}'

            TicketResponse.objects.create(
                ticket=ticket,
                author=request.user,
                content=status_message,
                is_staff_response=True
            )

            messages.success(request, f'Статус тикета #{pk} изменён')

    return redirect('support:detail', pk=pk)