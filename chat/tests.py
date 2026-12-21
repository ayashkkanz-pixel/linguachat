import tempfile

from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse

from .models import Conversation, Message
from .routing import websocket_urlpatterns
from .utils import unread_by_conversation

User = get_user_model()


class ChatTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("alua", "alua@mail.kz", "secret-pass-123")
        self.b = User.objects.create_user("john", "john@mail.kz", "secret-pass-123")
        self.chat = Conversation.get_or_create_direct(self.a, self.b)

    def test_direct_chat_is_reused(self):
        self.assertEqual(Conversation.get_or_create_direct(self.b, self.a), self.chat)
        self.assertEqual(Conversation.objects.count(), 1)

    def test_outsider_cannot_open_chat(self):
        stranger = User.objects.create_user("stranger", "s@mail.kz", "secret-pass-123")
        self.client.force_login(stranger)
        self.assertEqual(self.client.get(reverse("chat:conversation", args=[self.chat.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("chat:messages_json", args=[self.chat.pk])).status_code, 404)

    def test_form_fallback_message_and_unread_counter(self):
        self.client.force_login(self.a)
        self.client.post(reverse("chat:conversation", args=[self.chat.pk]), {"text": "Сәлем!"})
        self.assertEqual(Message.objects.get().text, "Сәлем!")
        self.assertEqual(unread_by_conversation(self.b), {self.chat.pk: 1})
        self.assertEqual(unread_by_conversation(self.a), {})

        self.client.force_login(self.b)
        self.client.get(reverse("chat:conversation", args=[self.chat.pk]))
        self.assertEqual(unread_by_conversation(self.b), {})

    def test_polling_returns_only_new_messages(self):
        first = Message.objects.create(conversation=self.chat, author=self.a, text="1")
        Message.objects.create(conversation=self.chat, author=self.b, text="2")
        self.client.force_login(self.a)
        data = self.client.get(reverse("chat:messages_json", args=[self.chat.pk]), {"after": first.id}).json()
        self.assertEqual([m["text"] for m in data["messages"]], ["2"])
        self.assertRegex(data["messages"][0]["date"], r"^\d{2}\.\d{2}\.\d{4}$")


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class VoiceMessageTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("alua", "alua@mail.kz", "secret-pass-123")
        self.b = User.objects.create_user("john", "john@mail.kz", "secret-pass-123")
        self.chat = Conversation.get_or_create_direct(self.a, self.b)
        self.url = reverse("chat:send_voice", args=[self.chat.pk])

    def test_voice_saved_with_server_chosen_name(self):
        self.client.force_login(self.a)
        audio = SimpleUploadedFile("x.html", b"\x1aE\xdf\xa3voice", content_type="audio/webm;codecs=opus")
        data = self.client.post(self.url, {"audio": audio, "duration": "67.4"}).json()
        message = Message.objects.get()
        self.assertEqual(data["message"]["duration"], "1:07")
        self.assertTrue(message.audio.name.endswith(".webm"))
        self.assertEqual(data["message"]["audio"], message.audio.url)
        self.assertEqual(unread_by_conversation(self.b), {self.chat.pk: 1})

    def test_bad_duration_becomes_zero(self):
        self.client.force_login(self.a)
        for value in ("inf", "nan", "abc", "-5"):
            audio = SimpleUploadedFile("v", b"voice", content_type="audio/ogg")
            self.assertEqual(self.client.post(self.url, {"audio": audio, "duration": value}).json()["message"]["duration"], "0:00")

    def test_non_audio_and_outsider_rejected(self):
        self.client.force_login(self.a)
        page = SimpleUploadedFile("x.html", b"<script>", content_type="text/html")
        self.assertEqual(self.client.post(self.url, {"audio": page}).status_code, 400)
        self.client.force_login(User.objects.create_user("stranger", "s@mail.kz", "secret-pass-123"))
        audio = SimpleUploadedFile("v", b"voice", content_type="audio/webm")
        self.assertEqual(self.client.post(self.url, {"audio": audio}).status_code, 404)
        self.assertFalse(Message.objects.exists())


class CallSignalTests(TransactionTestCase):
    def setUp(self):
        self.a = User.objects.create_user("alua", "alua@mail.kz", "secret-pass-123")
        self.b = User.objects.create_user("john", "john@mail.kz", "secret-pass-123")
        self.chat = Conversation.get_or_create_direct(self.a, self.b)

    async def connect(self, user):
        communicator = WebsocketCommunicator(URLRouter(websocket_urlpatterns), f"/ws/chat/{self.chat.pk}/")
        communicator.scope["user"] = user
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        return communicator

    async def test_signal_goes_only_to_partner(self):
        caller, callee = await self.connect(self.a), await self.connect(self.b)
        await caller.send_json_to({"type": "offer", "sdp": {"type": "offer", "sdp": "v=0"}})
        self.assertEqual(
            await callee.receive_json_from(), {"type": "offer", "sdp": {"type": "offer", "sdp": "v=0"}, "from": "alua"}
        )
        self.assertTrue(await caller.receive_nothing())
        self.assertEqual(await Message.objects.acount(), 0)

        await caller.disconnect()
        self.assertEqual((await callee.receive_json_from())["type"], "call-end")
        await callee.disconnect()
