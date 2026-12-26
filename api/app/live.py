import asyncio
import json
import logging
from dataclasses import dataclass, field

import psycopg
from sqlalchemy import select, func, make_url
from sqlalchemy.orm import Session

from app.db import DATABASE_URL
from app.models import FREE_SEATS, Event

CHANNEL = "seats"
logger = logging.getLogger("app.live")

LISTEN_DSN = make_url(DATABASE_URL).set(drivername="postgresql").render_as_string(hide_password=False)

def seats_snapshot(session: Session) -> list[dict]:
    """Снимок для потока: свободные места всех опубликованных и ещё не начавшихся.

    Формат тот же, что у сообщения seats: event_id, free_seats, capacity, status.
    Значения в снимке уже посчитаны запросом, а не в триггере.
    """
    rows = session.execute(
        select(Event.id, FREE_SEATS, Event.capacity)
        .where(Event.status == "published", Event.starts_at > func.now())
    ).all()
    return [
        {"event_id": event_id, "free_seats": free, "capacity": capacity, "status": "published"}
        for event_id, free, capacity in rows
    ]


@dataclass(eq=False)
class Subscription:
    queue: asyncio.Queue[str] = field(default_factory=lambda: asyncio.Queue(maxsize=100))
    dropped: bool = False


class SeatsHub:

    def __init__(self) -> None:
        self._subscriptions: set[Subscription] = set()

    @property
    def size(self) -> int:
        return len(self._subscriptions)

    def subscribe(self) -> Subscription:
        subscription = Subscription()
        self._subscriptions.add(subscription)
        return subscription

    def unsubscribe(self, subscription: Subscription) -> None:
        self._subscriptions.discard(subscription)

    def publish(self, payload: str) -> None:
        for subscription in list(self._subscriptions):
            try:
                subscription.queue.put_nowait(payload)
            except asyncio.QueueFull:
                subscription.dropped = True
                self._subscriptions.discard(subscription)

    async def listen(self) -> None:
        """Одно соединение LISTEN на весь процесс. Оборвалось — через 2 секунды заново."""
        while True:
            try:
                async with await psycopg.AsyncConnection.connect(LISTEN_DSN, autocommit=True) as conn:
                    await conn.execute(f"LISTEN {CHANNEL}")
                    logger.info("live: слушаю канал %s", CHANNEL)
                    async for notify in conn.notifies():
                        self.publish(notify.payload)
            except psycopg.OperationalError as exc:
                logger.warning("live: нет соединения с базой (%s), повтор через 2 с", exc)
                await asyncio.sleep(2)

class ViewersHub:
    """Кто сейчас смотрит мероприятие: счётчик в памяти процесса, рядом с SeatsHub.

    У каждого воркера (fastapi run --workers 2) свой такой словарь и свой счётчик:
    соединения зрителей живут в одном процессе, и общий итог так не собрать
    (почему и как это исправлять — в docs/hw-08.md).
    """

    def __init__(self) -> None:
        self._subscribers: dict[int, set[Subscription]] = {}

    def count(self, event_id: int) -> int:
        return len(self._subscribers.get(event_id, ()))

    def subscribe(self, event_id: int) -> Subscription:
        subscription = Subscription()
        self._subscribers.setdefault(event_id, set()).add(subscription)
        # новому зрителю — текущее число, остальным — на одного больше
        self._publish_count(event_id)
        return subscription

    def unsubscribe(self, event_id: int, subscription: Subscription) -> None:
        subscribers = self._subscribers.get(event_id)
        if subscribers is None:
            return
        subscribers.discard(subscription)
        if subscribers:
            self._publish_count(event_id)
        else:
            del self._subscribers[event_id]

    def _publish_count(self, event_id: int) -> None:
        payload = json.dumps({"count": self.count(event_id)})
        for subscription in list(self._subscribers.get(event_id, ())):
            try:
                subscription.queue.put_nowait(payload)
            except asyncio.QueueFull:
                subscription.dropped = True
                self._subscribers[event_id].discard(subscription)


hub = SeatsHub()
viewers = ViewersHub()