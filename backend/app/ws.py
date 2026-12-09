from fastapi import WebSocket


class ConnectionManager:
    """Бөлме бойынша WebSocket қосылымдарын басқарады."""

    def __init__(self) -> None:
        self.rooms: dict[int, dict[WebSocket, dict]] = {}

    async def connect(self, room_id: int, ws: WebSocket, user: dict) -> None:
        await ws.accept()
        self.rooms.setdefault(room_id, {})[ws] = user

    def disconnect(self, room_id: int, ws: WebSocket) -> None:
        conns = self.rooms.get(room_id)
        if not conns:
            return
        conns.pop(ws, None)
        if not conns:
            self.rooms.pop(room_id, None)

    def online_users(self, room_id: int) -> list[dict]:
        seen: dict[int, dict] = {}
        for u in self.rooms.get(room_id, {}).values():
            seen[u["id"]] = u
        return list(seen.values())

    def online_count(self, room_id: int) -> int:
        return len(self.online_users(room_id))

    def is_online(self, user_id: int) -> bool:
        return any(u["id"] == user_id for conns in self.rooms.values() for u in conns.values())

    def total_online(self) -> int:
        return len({u["id"] for conns in self.rooms.values() for u in conns.values()})

    async def broadcast(self, room_id: int, payload: dict, exclude: WebSocket | None = None) -> None:
        for ws in list(self.rooms.get(room_id, {})):
            if ws is exclude:
                continue
            try:
                await ws.send_json(payload)
            except Exception:
                self.disconnect(room_id, ws)


manager = ConnectionManager()
