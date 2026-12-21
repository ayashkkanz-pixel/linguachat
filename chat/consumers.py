import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from .models import Conversation, ConversationMember, Message
from .utils import group_name

# Қоңырау кезінде браузерлер арасында тек жіберіліп отыратын WebRTC сигналдары
CALL_SIGNALS = {"call-invite", "call-accept", "call-decline", "call-end", "offer", "answer", "ice"}


class ChatConsumer(AsyncWebsocketConsumer):
    """Нақты уақыттағы чат: ws://<host>/ws/chat/<conversation_id>/"""

    async def connect(self):
        self.user = self.scope["user"]
        self.conversation_id = int(self.scope["url_route"]["kwargs"]["conversation_id"])
        if not self.user.is_authenticated or not await self.is_member():
            await self.close()
            return
        self.group_name = group_name(self.conversation_id)
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if hasattr(self, "group_name"):
            # бет жабылса, серіктестегі қоңырау терезесі де жабылады
            await self.relay({"type": "call-end"})
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        try:
            data = json.loads(text_data or "{}")
        except ValueError:
            return

        if data.get("type") in CALL_SIGNALS:
            await self.relay(data)
            return

        if data.get("type") == "typing":
            await self.channel_layer.group_send(
                self.group_name,
                {"type": "chat.typing", "user_id": self.user.id, "username": self.user.username},
            )
            return

        text = (data.get("text") or "").strip()[:2000]
        if not text:
            return
        payload = await self.save_message(text)
        await self.channel_layer.group_send(self.group_name, {"type": "chat.message", "message": payload})

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({"type": "message", "message": event["message"]}))

    async def relay(self, data):
        data["from"] = self.user.username
        await self.channel_layer.group_send(
            self.group_name, {"type": "chat.signal", "user_id": self.user.id, "data": data}
        )

    async def chat_signal(self, event):
        # сол пайдаланушының басқа қойындыларына да жібермейміз
        if event["user_id"] != self.user.id:
            await self.send(text_data=json.dumps(event["data"]))

    async def chat_typing(self, event):
        if event["user_id"] != self.user.id:
            await self.send(text_data=json.dumps({"type": "typing", "username": event["username"]}))

    @database_sync_to_async
    def is_member(self):
        return ConversationMember.objects.filter(conversation_id=self.conversation_id, user=self.user).exists()

    @database_sync_to_async
    def save_message(self, text):
        message = Message.objects.create(conversation_id=self.conversation_id, author=self.user, text=text)
        Conversation.objects.filter(pk=self.conversation_id).update(updated_at=message.created_at)
        ConversationMember.objects.filter(conversation_id=self.conversation_id, user=self.user).update(
            last_read_at=message.created_at
        )
        return message.to_dict()
