from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import OuterRef, Subquery
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .models import Conversation, ConversationMember, Message
from .utils import broadcast_message, unread_by_conversation

User = get_user_model()


def conversation_items(user):
    """Пайдаланушының барлық чаттары: серіктес, соңғы хабарлама, оқылмағандар саны."""
    last_id = Message.objects.filter(conversation=OuterRef("conversation")).order_by("-created_at", "-id").values("id")[:1]
    memberships = list(
        user.chat_memberships.select_related("conversation")
        .prefetch_related("conversation__members__user__profile")
        .annotate(last_id=Subquery(last_id))
        .order_by("-conversation__updated_at")
    )
    last = Message.objects.select_related("author").in_bulk([m.last_id for m in memberships if m.last_id])
    unread = unread_by_conversation(user)
    return [
        {
            "conversation": m.conversation,
            "other": m.conversation.other_member(user),
            "last": last.get(m.last_id),
            "unread": unread.get(m.conversation_id, 0),
        }
        for m in memberships
    ]


@login_required
def inbox(request):
    return render(request, "chat/inbox.html", {"items": conversation_items(request.user)})


@login_required
def conversation_detail(request, pk):
    conversation = get_object_or_404(Conversation, pk=pk, members__user=request.user)

    # WebSocket жұмыс істемесе — қарапайым форма арқылы жіберу (fallback)
    if request.method == "POST":
        text = (request.POST.get("text") or "").strip()[:2000]
        if text:
            message = Message.objects.create(conversation=conversation, author=request.user, text=text)
            conversation.updated_at = message.created_at
            conversation.save(update_fields=["updated_at"])
            broadcast_message(message)
        return redirect("chat:conversation", pk=pk)

    chat_messages = list(
        conversation.messages.select_related("author__profile").order_by("-created_at", "-id")[:150]
    )
    chat_messages.reverse()
    ConversationMember.objects.filter(conversation=conversation, user=request.user).update(
        last_read_at=timezone.now()
    )

    context = {
        "conversation": conversation,
        "other": conversation.other_member(request.user),
        "chat_messages": chat_messages,
        "last_id": chat_messages[-1].id if chat_messages else 0,
        "items": conversation_items(request.user),
        "ice_servers": settings.WEBRTC_ICE_SERVERS,
    }
    return render(request, "chat/conversation.html", context)


@login_required
@require_POST
def start_conversation(request, username):
    other = get_object_or_404(User, username=username, is_active=True)
    if other == request.user:
        messages.info(request, _("Өзіңізге хабарлама жаза алмайсыз."))
        return redirect("accounts:partners")
    conversation = Conversation.get_or_create_direct(request.user, other)
    return redirect("chat:conversation", pk=conversation.pk)


@login_required
def messages_json(request, pk):
    """WebSocket қолжетімсіз болғанда JS осы адресті сұрап, жаңа хабарламаларды алады."""
    conversation = get_object_or_404(Conversation, pk=pk, members__user=request.user)
    try:
        after = int(request.GET.get("after", 0))
    except ValueError:
        after = 0
    qs = conversation.messages.filter(id__gt=after).select_related("author__profile").order_by("created_at", "id")
    return JsonResponse({"messages": [m.to_dict() for m in qs[:100]]})


@login_required
@require_POST
def mark_read(request, pk):
    updated = ConversationMember.objects.filter(conversation_id=pk, user=request.user).update(
        last_read_at=timezone.now()
    )
    return JsonResponse({"ok": bool(updated)})


VOICE_MAX_BYTES = 5 * 1024 * 1024
VOICE_TYPES = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/mpeg": "mp3"}


@login_required
@require_POST
def send_voice(request, pk):
    """Браузерде жазылған дауыстық хабарламаны қабылдайды (MediaRecorder → webm/ogg/mp4)."""
    conversation = get_object_or_404(Conversation, pk=pk, members__user=request.user)
    audio = request.FILES.get("audio")
    ext = VOICE_TYPES.get((audio.content_type or "").split(";")[0]) if audio else None
    if not ext or audio.size > VOICE_MAX_BYTES:
        return JsonResponse({"error": _("Дауыстық хабарлама жарамсыз немесе тым үлкен.")}, status=400)
    audio.name = f"voice.{ext}"  # клиент берген атауға сенбейміз: /media/ ішінде .html болмауы керек
    try:
        duration = min(max(round(float(request.POST.get("duration", 0))), 0), 3600)
    except (ValueError, OverflowError):  # nan, inf, мәтін
        duration = 0
    message = Message.objects.create(conversation=conversation, author=request.user, audio=audio, duration=duration)
    conversation.updated_at = message.created_at
    conversation.save(update_fields=["updated_at"])
    ConversationMember.objects.filter(conversation=conversation, user=request.user).update(
        last_read_at=message.created_at
    )
    broadcast_message(message)
    return JsonResponse({"message": message.to_dict()})
