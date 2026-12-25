from fastapi import APIRouter, HTTPException, status

from app import storage
from app.schemas import Club, ClubCreate, ErrorResponse, Room

router = APIRouter(prefix="/api", tags=["Справочники"])

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Клуб не найден"}}
NAME_TAKEN = {409: {"model": ErrorResponse, "description": "Клуб с таким названием уже есть (без учёта регистра)"}}
HAS_EVENTS = {409: {"model": ErrorResponse, "description": "У клуба есть мероприятия — в detail указано, сколько"}}


def get_club_or_404(club_id: int) -> dict:
    club = storage.CLUBS.get(club_id)
    if club is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    return club


def ensure_name_is_free(name: str, club_id: int | None = None) -> None:
    """Названия клубов уникальны без учёта регистра: «IT-клуб» и «it-клуб» — один клуб."""
    for other in storage.CLUBS.values():
        if other["id"] != club_id and other["name"].casefold() == name.casefold():
            raise HTTPException(status.HTTP_409_CONFLICT, f"Клуб с названием «{other['name']}» уже есть")


@router.get("/clubs", response_model=list[Club], summary="Клубы")
def list_clubs():
    return list(storage.CLUBS.values())


@router.get("/clubs/{club_id}", response_model=Club, responses=NOT_FOUND, summary="Один клуб")
def get_club(club_id: int):
    return get_club_or_404(club_id)


@router.post(
    "/clubs",
    response_model=Club,
    status_code=status.HTTP_201_CREATED,
    responses=NAME_TAKEN,
    summary="Создать клуб",
)
def create_club(payload: ClubCreate):
    """Создаёт клуб. Название — от 2 до 100 символов, пробелы по краям обрезаются.
    Названия сравниваются без учёта регистра: 409, если такой клуб уже есть.
    422 — название короче 2 или длиннее 100 символов."""
    ensure_name_is_free(payload.name)
    club = {"id": storage.next_club_id(), "name": payload.name}
    storage.CLUBS[club["id"]] = club
    return club


@router.patch(
    "/clubs/{club_id}",
    response_model=Club,
    responses={**NOT_FOUND, **NAME_TAKEN},
    summary="Переименовать клуб",
)
def update_club(club_id: int, payload: ClubCreate):
    """Меняет название клуба. Проверки те же, что при создании: 404 — клуба нет,
    409 — название уже занято другим клубом, 422 — название короче 2 или длиннее 100 символов."""
    club = get_club_or_404(club_id)
    ensure_name_is_free(payload.name, club_id=club_id)
    club["name"] = payload.name
    return club


@router.delete(
    "/clubs/{club_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**NOT_FOUND, **HAS_EVENTS},
    summary="Удалить клуб",
)
def delete_club(club_id: int):
    """Удаляет клуб, только если у него нет мероприятий. Если мероприятия есть — 409,
    в тексте ошибки указано, сколько их."""
    club = get_club_or_404(club_id)
    events = [event for event in storage.EVENTS.values() if event["club_id"] == club_id]
    if events:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"У клуба «{club['name']}» есть мероприятия: {len(events)}. Сначала удалите их",
        )
    del storage.CLUBS[club_id]


@router.get("/rooms", response_model=list[Room], summary="Аудитории")
def list_rooms():
    return list(storage.ROOMS.values())
