from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q, Max
from django.views.decorators.http import require_POST
from django.utils import timezone
from .models import ChatRoom, Message
from accounts.models import CustomUser


@login_required
def chat_list(request):
    """Список чатов пользователя"""
    chats = ChatRoom.objects.filter(
        Q(course_author=request.user) | Q(student=request.user)
    ).annotate(
        last_message_time=Max('messages__created_at')
    ).order_by('-last_message_time')

    chat_data = []
    for chat in chats:
        other_user = chat.student if chat.course_author == request.user else chat.course_author
        last_message = chat.get_last_message()
        unread_count = chat.get_unread_count(request.user)

        chat_data.append({
            'chat': chat,
            'other_user': other_user,
            'last_message': last_message,
            'unread_count': unread_count,
        })

    return render(request, 'chat/chat_list.html', {'chats': chat_data})


@login_required
def chat_room(request, room_id):
    """Комната чата"""
    room = get_object_or_404(ChatRoom, pk=room_id)

    # Проверяем доступ
    if request.user not in [room.course_author, room.student]:
        messages.error(request, 'У вас нет доступа к этому чату')
        return redirect('chat:list')

    # Отмечаем сообщения как прочитанные
    Message.objects.filter(
        room=room,
        is_read=False
    ).exclude(sender=request.user).update(is_read=True)

    # Получаем сообщения
    chat_messages = room.messages.select_related('sender').order_by('created_at')

    other_user = room.student if room.course_author == request.user else room.course_author

    context = {
        'room': room,
        'messages': chat_messages,
        'other_user': other_user,
    }
    return render(request, 'chat/chat_room.html', context)


@login_required
def start_chat(request, author_id):
    """Начать чат с пользователем"""
    author = get_object_or_404(CustomUser, pk=author_id)

    if author == request.user:
        messages.error(request, 'Вы не можете начать чат с самим собой')
        return redirect('home')

    # Ищем существующий чат или создаем новый
    # Проверяем оба варианта - пользователь может быть автором или студентом
    room = ChatRoom.objects.filter(
        Q(course_author=author, student=request.user) |
        Q(course_author=request.user, student=author)
    ).first()

    if not room:
        room = ChatRoom.objects.create(
            course_author=author,
            student=request.user
        )

    return redirect('chat:room', room_id=room.pk)


@login_required
@require_POST
def send_message(request, room_id):
    """Отправка сообщения (AJAX)"""
    room = get_object_or_404(ChatRoom, pk=room_id)

    # Проверяем доступ
    if request.user not in [room.course_author, room.student]:
        return JsonResponse({'status': 'error', 'message': 'Нет доступа'}, status=403)

    content = request.POST.get('message', '').strip()

    if not content:
        return JsonResponse({'status': 'error', 'message': 'Пустое сообщение'}, status=400)

    # Создаем сообщение
    message = Message.objects.create(
        room=room,
        sender=request.user,
        content=content
    )

    # Обновляем время последнего сообщения в комнате
    room.updated_at = timezone.now()
    room.save(update_fields=['updated_at'])

    return JsonResponse({
        'status': 'success',
        'message': {
            'id': message.pk,
            'content': message.content,
            'sender_id': message.sender.pk,
            'sender_nickname': message.sender.nickname,
            'sender_avatar': message.sender.avatar.url if message.sender.avatar else None,
            'timestamp': message.created_at.strftime('%H:%M'),
            'is_own': True,
        }
    })


@login_required
def get_messages(request, room_id):
    """Получение новых сообщений (AJAX polling)"""
    room = get_object_or_404(ChatRoom, pk=room_id)

    # Проверяем доступ
    if request.user not in [room.course_author, room.student]:
        return JsonResponse({'status': 'error'}, status=403)

    # Получаем ID последнего известного сообщения
    last_id = request.GET.get('last_id', 0)
    try:
        last_id = int(last_id)
    except (ValueError, TypeError):
        last_id = 0

    # Получаем новые сообщения
    new_messages = room.messages.filter(pk__gt=last_id).select_related('sender').order_by('created_at')

    # Отмечаем сообщения как прочитанные
    new_messages.exclude(sender=request.user).update(is_read=True)

    messages_data = []
    for msg in new_messages:
        messages_data.append({
            'id': msg.pk,
            'content': msg.content,
            'sender_id': msg.sender.pk,
            'sender_nickname': msg.sender.nickname,
            'sender_avatar': msg.sender.avatar.url if msg.sender.avatar else None,
            'timestamp': msg.created_at.strftime('%H:%M'),
            'is_own': msg.sender == request.user,
        })

    return JsonResponse({
        'status': 'success',
        'messages': messages_data
    })


@login_required
def get_unread_count(request):
    """Получить количество непрочитанных сообщений"""
    chats = ChatRoom.objects.filter(
        Q(course_author=request.user) | Q(student=request.user)
    )

    total_unread = 0
    for chat in chats:
        total_unread += chat.get_unread_count(request.user)

    return JsonResponse({'unread_count': total_unread})