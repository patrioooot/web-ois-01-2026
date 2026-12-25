"""Гонка за аудиторию: три одновременных запроса создают мероприятия
в одной аудитории на одно и то же время.

Запуск (там, где доступен API, например в контейнере api):
    python scripts/race_rooms.py
    API_URL=http://localhost:8000 python scripts/race_rooms.py
    python scripts/race_rooms.py 2027-01-15T18:00     # своё время начала

Скрипт ничего не пишет в базу напрямую — только HTTP-запросы к API.
"""
from __future__ import annotations

import os
import random
import sys
import threading
from collections import Counter
from datetime import datetime, timedelta, timezone

import httpx

BASE_URL = os.environ.get("API_URL", "http://localhost:8000").rstrip("/")
TOMSK = timezone(timedelta(hours=7))
THREADS = 3
DURATION = timedelta(hours=1)
CAPACITY = 10


def pick_slot() -> datetime:
    """Время начала: случайный день в пределах года вперёд, 18:00 по Томску.

    День случайный, чтобы прошлый запуск не мешал нынешнему: созданное им
    мероприятие остаётся в статусе «на модерации» и держит аудиторию.
    """
    day = datetime.now(TOMSK) + timedelta(days=random.randint(2, 365))
    return day.replace(hour=18, minute=0, second=0, microsecond=0)


def main() -> None:
    if len(sys.argv) > 1:
        starts_at = datetime.fromisoformat(sys.argv[1])
        if starts_at.tzinfo is None:
            starts_at = starts_at.replace(tzinfo=TOMSK)
    else:
        starts_at = pick_slot()
    ends_at = starts_at + DURATION

    with httpx.Client(base_url=BASE_URL, timeout=30) as client:
        room = max(client.get("/api/rooms").json(), key=lambda r: r["capacity"])
        # Клуб берём из афиши: GET /api/clubs в этой ветке падает с 500
        # (order_by после scalars), а из клуба нужен только id.
        events = client.get("/api/events", params={"size": 1}).json()["items"]
    club_id = events[0]["club_id"] if events else 1

    payload = {
        "title": "",
        "description": "Гонка за аудиторию: три одновременных запроса",
        "club_id": club_id,
        "room_id": room["id"],
        "starts_at": starts_at.isoformat(),
        "ends_at": ends_at.isoformat(),
        "capacity": CAPACITY,
    }

    print(f"API: {BASE_URL}")
    print(f"Аудитория: {room['name']} (id {room['id']}, вмещает {room['capacity']})")
    print(f"Клуб: id {club_id}")
    print(f"Время: {starts_at:%d.%m.%Y %H:%M}–{ends_at:%H:%M} (Томск)")
    print(f"Одновременных запросов: {THREADS}\n")

    barrier = threading.Barrier(THREADS)
    results: list[tuple[int, int, str]] = []
    lock = threading.Lock()

    def worker(n: int) -> None:
        body = {**payload, "title": f"Гонка за аудиторию №{n}"}
        with httpx.Client(base_url=BASE_URL, timeout=30) as client:
            barrier.wait()  # все три потока стартуют одновременно
            response = client.post("/api/events", json=body)
        if response.status_code == 201:
            detail = f"создано мероприятие id {response.json()['id']}"
        else:
            detail = response.json().get("detail", "")
        with lock:
            results.append((n, response.status_code, detail))

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(1, THREADS + 1)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    for n, code, detail in sorted(results):
        print(f"Поток {n}: HTTP {code} — {detail}")

    codes = Counter(code for _, code, _ in results)
    print()
    print(f"Итог: создано мероприятий — {codes.get(201, 0)}; коды ответов — {dict(sorted(codes.items()))}")
    for text, count in Counter(detail for _, code, detail in results if code != 201).items():
        print(f"  {count}× {text}")


if __name__ == "__main__":
    main()
