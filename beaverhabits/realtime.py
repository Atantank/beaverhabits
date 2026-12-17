from fastapi import WebSocket

from beaverhabits.events import HabitListChanged, TickChanged, subscribe
from beaverhabits.logger import logger


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)

    async def broadcast(self, event: TickChanged, sender: WebSocket | None = None) -> None:
        message = {
            "type": "tick_changed",
            "habit_id": event.habit_id,
            "day": event.day.strftime("%Y-%m-%d"),
            "done": event.done,
            "text": event.text,
            "timestamp": event.timestamp,
        }
        for connection in list(self._connections):
            if sender is not None and connection is sender:
                continue
            try:
                await connection.send_json(message)
            except Exception as error:
                logger.warning(
                    f"[ws] broadcast failed habit={event.habit_id} "
                    f"day={message['day']} error={error}"
                )
                self.disconnect(connection)
            else:
                logger.info(
                    f"[ws] broadcast tick_changed "
                    f"habit={event.habit_id} day={message['day']}"
                )

    async def broadcast_habit_list(
        self, event: HabitListChanged, sender: WebSocket | None = None
    ) -> None:
        message = {"type": "habit_list_changed", **event.payload}
        for connection in list(self._connections):
            if sender is not None and connection is sender:
                continue
            try:
                await connection.send_json(message)
            except Exception as error:
                logger.warning(
                    f"[ws] broadcast habit_list_changed failed error={error}"
                )
                self.disconnect(connection)
            else:
                logger.info("[ws] broadcast habit_list_changed")


manager = ConnectionManager()


@subscribe(TickChanged)
async def broadcast_tick_changed(event: TickChanged) -> None:
    await manager.broadcast(event)


@subscribe(HabitListChanged)
async def broadcast_habit_list_changed(event: HabitListChanged) -> None:
    await manager.broadcast_habit_list(event)
