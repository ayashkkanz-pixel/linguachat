"""Достық байланыстармен жұмыс істейтін көмекші функциялар."""
from django.contrib.auth import get_user_model
from django.db.models import Q

from .models import FriendRequest

User = get_user_model()


def friend_ids(user):
    rows = FriendRequest.objects.filter(status=FriendRequest.ACCEPTED).filter(
        Q(from_user=user) | Q(to_user=user)
    ).values_list("from_user_id", "to_user_id")
    return {b if a == user.id else a for a, b in rows}


def friends_of(user):
    return User.objects.filter(id__in=friend_ids(user), is_active=True).select_related("profile__native_language")


def relation(me, other):
    """(күйі, сұраныс): self | friends | outgoing | incoming | none"""
    if me.pk == other.pk:
        return "self", None
    requests = list(
        FriendRequest.objects.filter(
            Q(from_user=me, to_user=other) | Q(from_user=other, to_user=me)
        ).order_by("-created_at")
    )
    for req in requests:
        if req.status == FriendRequest.ACCEPTED:
            return "friends", req
    for req in requests:
        if req.status == FriendRequest.PENDING:
            return ("outgoing" if req.from_user_id == me.id else "incoming"), req
    return "none", None


def relations_map(me):
    """Іздеу бетіндегі карточкалар үшін барлық байланыстарды бір сұраныспен алу."""
    result = {}
    requests = FriendRequest.objects.filter(Q(from_user=me) | Q(
        to_user=me)).exclude(status=FriendRequest.DECLINED)
    for req in requests:
        other_id = req.to_user_id if req.from_user_id == me.id else req.from_user_id
        if req.status == FriendRequest.ACCEPTED:
            result[other_id] = ("friends", req)
        elif other_id not in result:
            result[other_id] = (
                ("outgoing" if req.from_user_id == me.id else "incoming"), req)
    return result


def incoming_count(user):
    return FriendRequest.objects.filter(to_user=user, status=FriendRequest.PENDING).count()
