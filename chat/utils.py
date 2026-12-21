import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db.models import Count, F, Q

logger = logging.getLogger(__name__)


def group_name(conversation_id):
    return f"chat_{conversation_id}"


def unread_by_conversation(user):
    """{conversation_id: оқылмаған хабарлама саны} бір сұраныспен."""
    from .models import Message

    rows = (
        Message.objects.filter(
            Q(conversation__members__last_read_at__isnull=True)
            | Q(created_at__gt=F("conversation__members__last_read_at")),
            conversation__members__user=user,
        )
        .exclude(author=user)
        .values_list("conversation_id")
        .annotate(n=Count("id"))
    )
    return dict(rows)


def unread_total(user):
    return sum(unread_by_conversation(user).values())


def broadcast_message(message):
    """Қарапайым POST арқылы жіберілген хабарламаны WebSocket тыңдаушыларына таратады."""
    layer = get_channel_layer()
    if layer is None:
        return
    try:
        async_to_sync(layer.group_send)(
            group_name(message.conversation_id), {"type": "chat.message", "message": message.to_dict()}
        )
    except Exception:  # хабарлама сақталды; Redis құласа, серіктес оны polling арқылы алады
        logger.warning("WebSocket-ке тарату мүмкін болмады", exc_info=True)
