import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone
from .models import ChatRoom, Message
from accounts.models import CustomUser


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group_name = f'chat_{self.room_id}'
        self.user = self.scope['user']

        if not self.user.is_authenticated:
            await self.close()
            return

        # Проверяем, имеет ли пользователь доступ к этой комнате
        has_access = await self.check_room_access()
        if not has_access:
            await self.close()
            return

        # Присоединяемся к группе комнаты
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()

        # Отмечаем сообщения как прочитанные
        await self.mark_messages_read()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        data = json.loads(text_data)
        message = data.get('message', '').strip()

        if not message:
            return

        # Сохраняем сообщение в БД
        saved_message = await self.save_message(message)

        # Отправляем сообщение в группу
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message': message,
                'sender_id': self.user.id,
                'sender_nickname': self.user.nickname,
                'sender_avatar': self.user.avatar.url if self.user.avatar else '/static/images/default_avatar.png',
                'timestamp': saved_message.created_at.strftime('%H:%M'),
                'message_id': saved_message.id,
            }
        )

    async def chat_message(self, event):
        # Отправляем сообщение клиенту
        await self.send(text_data=json.dumps({
            'type': 'message',
            'message': event['message'],
            'sender_id': event['sender_id'],
            'sender_nickname': event['sender_nickname'],
            'sender_avatar': event['sender_avatar'],
            'timestamp': event['timestamp'],
            'message_id': event['message_id'],
            'is_own': event['sender_id'] == self.user.id,
        }))

    @database_sync_to_async
    def check_room_access(self):
        try:
            room = ChatRoom.objects.get(pk=self.room_id)
            return self.user in [room.course_author, room.student]
        except ChatRoom.DoesNotExist:
            return False

    @database_sync_to_async
    def save_message(self, content):
        room = ChatRoom.objects.get(pk=self.room_id)
        message = Message.objects.create(
            room=room,
            sender=self.user,
            content=content
        )
        room.updated_at = timezone.now()
        room.save(update_fields=['updated_at'])
        return message

    @database_sync_to_async
    def mark_messages_read(self):
        room = ChatRoom.objects.get(pk=self.room_id)
        Message.objects.filter(
            room=room,
            is_read=False
        ).exclude(sender=self.user).update(is_read=True)