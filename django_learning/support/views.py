from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.core.paginator import Paginator
from django.db.models import Q, Count
from .models import SupportTicket, TicketResponse
from .forms import SupportTicketForm, TicketResponseForm
from accounts.decorators import admin_required


def ticket_create(request):
    """Создание нового тикета"""
    if request.method == 'POST':
        form = SupportTicketForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            if request.user.is_authenticated:
                ticket.user = request.user
                if not ticket.email:
                    ticket.email = request.user.email
            ticket.save()
            messages.success(request,
                             f'Ваше обращение #{ticket.pk} успешно отправлено! '
                             'Мы свяжемся с вами в ближайшее время.'
                             )
            if request.user.is_authenticated:
                return redirect('support:detail', pk=ticket.pk)
            return redirect('home')
    else:
        initial = {}
        if request.user.is_authenticated:
            initial['email'] = request.user.email
        form = SupportTicketForm(initial=initial)

    return render(request, 'support/ticket_create.html', {'form': form})


@login_required
def ticket_list(request):
    """Список тикетов пользователя"""
    if request.user.is_admin_role():
        # Админы видят все тикеты
        tickets = SupportTicket.objects.all()
    else:
        # Пользователи видят только свои
        tickets = SupportTicket.objects.filter(user=request.user)

    # Статистика
    stats = {
        'total': tickets.count(),
        'open': tickets.filter(status='open').count(),
        'in_progress': tickets.filter(status='in_progress').count(),
        'resolved': tickets.filter(status='resolved').count(),
    }

    # Фильтрация по поиску
    search = request.GET.get('search', '').strip()
    if search:
        tickets = tickets.filter(
            Q(subject__icontains=search) |
            Q(description__icontains=search)
        )

    # Фильтрация по статусу
    status = request.GET.get('status', '').strip()
    if status:
        tickets = tickets.filter(status=status)

    # Фильтрация по приоритету
    priority = request.GET.get('priority', '').strip()
    if priority:
        tickets = tickets.filter(priority=priority)

    # Сортировка (новые первые)
    tickets = tickets.order_by('-created_at')

    # Пагинация
    paginator = Paginator(tickets, 10)
    page = request.GET.get('page')
    tickets = paginator.get_page(page)

    context = {
        'tickets': tickets,
        'stats': stats,
    }
    return render(request, 'support/ticket_list.html', context)


@login_required
def ticket_detail(request, pk):
    """Детали тикета и ответы"""
    ticket = get_object_or_404(SupportTicket, pk=pk)

    # Проверяем доступ
    if not request.user.is_admin_role() and ticket.user != request.user:
        messages.error(request, 'У вас нет доступа к этому обращению')
        return redirect('support:list')

    if request.method == 'POST':
        form = TicketResponseForm(request.POST)
        if form.is_valid():
            response = form.save(commit=False)
            response.ticket = ticket
            response.author = request.user
            response.is_staff_response = request.user.is_admin_role()
            response.save()

            # Обновляем статус тикета
            if request.user.is_admin_role():
                if ticket.status == 'open':
                    ticket.status = 'in_progress'
                    ticket.assigned_to = request.user
                    ticket.save()

            messages.success(request, 'Ответ отправлен')
            return redirect('support:detail', pk=pk)
    else:
        form = TicketResponseForm()

    responses = ticket.responses.select_related('author').order_by('created_at')

    context = {
        'ticket': ticket,
        'responses': responses,
        'form': form,
    }
    return render(request, 'support/ticket_detail.html', context)


@login_required
def ticket_close(request, pk):
    """Закрытие тикета"""
    ticket = get_object_or_404(SupportTicket, pk=pk)

    if not request.user.is_admin_role() and ticket.user != request.user:
        messages.error(request, 'У вас нет прав на закрытие этого обращения')
        return redirect('support:detail', pk=pk)

    if request.method == 'POST':
        ticket.status = 'closed'
        ticket.resolved_at = timezone.now()
        ticket.save()
        messages.success(request, 'Обращение закрыто')

    return redirect('support:detail', pk=pk)