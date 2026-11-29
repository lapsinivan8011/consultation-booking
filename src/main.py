"""Точка входа FastAPI для сервиса записи на консультации."""

from fastapi import Depends, FastAPI, HTTPException, Path
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

# Создаём основное приложение FastAPI (настройки для Swagger UI)
app = FastAPI(
    title="Сервис записи на консультации",
    version="0.1.0",
    description=(
        "Учебный проект по МДК 02.02. "
        "Нажмите кнопку **Authorize** справа сверху и введите роль "
        "`student` или `teacher` для переключения прав доступа."
    ),
)

# Настраиваем чтение роли пользователя из HTTP-заголовка X-Role
role_header = APIKeyHeader(
    name="X-Role",
    auto_error=False,
    description="Роль пользователя: `student` (студент) или `teacher` (преподаватель)",
)

# Хранилище данных в оперативной памяти (вместо БД для MVP)
DEFAULT_SLOTS: list[dict[str, object]] = [
    {"id": 1, "time": "10:00", "available": True},
    {"id": 2, "time": "11:00", "available": True},
    {"id": 3, "time": "14:00", "available": False},
]
BOOKINGS: list[dict[str, object]] = []
NOTIFICATIONS: list[dict[str, object]] = []


# --- Модели входных данных (проверяют, что прислал клиент) ---

class BookingRequest(BaseModel):
    """Данные для записи на слот консультации."""

    slot_id: int = Field(
        description="ID свободного слота (список доступен в GET /slots)",
        examples=[1],
    )
    client_name: str = Field(
        description="Имя и фамилия студента",
        examples=["Иван Иванов"],
    )


class SlotCreateRequest(BaseModel):
    """Данные для создания нового слота."""

    time: str = Field(
        min_length=1,
        description="Время консультации (например, 16:00)",
        examples=["16:00"],
    )


# --- Вспомогательные функции проверки прав ---

def _get_role(x_role: str | None = Depends(role_header)) -> str:
    """Возвращает роль из заголовка X-Role (если не указана — по умолчанию student)."""
    return x_role or "student"


def _require_teacher(x_role: str) -> None:
    """Блокирует доступ (403), если роль не teacher."""
    if x_role != "teacher":
        raise HTTPException(
            status_code=403,
            detail="Доступ запрещён: требуется роль преподавателя (teacher)",
        )


# --- Эндпоинты API ---

@app.get(
    "/health",
    tags=["Система"],
    summary="Проверка работоспособности сервиса",
)
def health_check() -> dict[str, str]:
    """Возвращает статус работы сервера."""
    return {"status": "ok"}


@app.get(
    "/slots",
    tags=["Слоты"],
    summary="Получить список всех слотов",
)
def list_slots() -> dict[str, list[dict[str, object]]]:
    """Показывает все слоты консультаций и их статус (свободен / занят)."""
    return {"slots": [dict(slot) for slot in DEFAULT_SLOTS]}


@app.post(
    "/slots",
    status_code=201,
    tags=["Слоты"],
    summary="Создать новый слот (только преподаватель)",
    responses={
        201: {"description": "Слот успешно создан"},
        403: {"description": "Нет прав — требуется роль teacher"},
        422: {"description": "Ошибка валидации — время слота не может быть пустым"},
    },
)
def create_slot(
    payload: SlotCreateRequest,
    x_role: str = Depends(_get_role),
) -> dict[str, object]:
    """Добавляет новый свободный слот в расписание. Доступно только роли `teacher`."""
    _require_teacher(x_role)
    new_id = max((int(slot["id"]) for slot in DEFAULT_SLOTS), default=0) + 1
    new_slot: dict[str, object] = {
        "id": new_id,
        "time": payload.time,
        "available": True,
    }
    DEFAULT_SLOTS.append(new_slot)
    return {"slot": dict(new_slot)}


@app.get(
    "/bookings",
    tags=["Записи на консультации"],
    summary="Список всех записей",
)
def list_bookings() -> dict[str, list[dict[str, object]]]:
    """Возвращает список всех активных записей студентов."""
    return {"bookings": [dict(booking) for booking in BOOKINGS]}


@app.post(
    "/bookings",
    status_code=201,
    tags=["Записи на консультации"],
    summary="Записаться на свободный слот (только студент)",
    responses={
        201: {"description": "Запись успешно создана"},
        403: {"description": "Нет прав — записываться может только студент (student)"},
        404: {"description": "Слот с указанным ID не найден"},
        409: {"description": "Конфликт — выбранный слот уже занят"},
    },
)
def create_booking(
    payload: BookingRequest,
    x_role: str = Depends(_get_role),
) -> dict[str, object]:
    """Бронирует свободный слот на имя студента. Доступно только роли `student`."""
    if x_role != "student":
        raise HTTPException(
            status_code=403,
            detail="Доступ запрещён: записываться может только студент (student)",
        )

    # Ищем слот по ID
    target_slot = next(
        (slot for slot in DEFAULT_SLOTS if slot["id"] == payload.slot_id),
        None,
    )
    if target_slot is None:
        raise HTTPException(status_code=404, detail="Слот с указанным ID не найден")
    if not target_slot["available"]:
        raise HTTPException(status_code=409, detail="Слот уже занят другим студентом")

    # Помечаем слот занятым, сохраняем запись и пишем событие в журнал уведомлений
    target_slot["available"] = False
    booking: dict[str, object] = {
        "id": len(BOOKINGS) + 1,
        "slot_id": payload.slot_id,
        "client_name": payload.client_name,
    }
    BOOKINGS.append(booking)
    NOTIFICATIONS.append(
        {
            "event": "booking_created",
            "booking_id": booking["id"],
            "client_name": payload.client_name,
            "status": "sent",
        }
    )
    return {"booking": dict(booking)}


@app.delete(
    "/bookings/{booking_id}",
    status_code=204,
    tags=["Записи на консультации"],
    summary="Отменить запись и освободить слот",
    responses={
        204: {"description": "Запись отменена, слот снова свободен"},
        404: {"description": "Запись с указанным ID не найдена"},
    },
)
def cancel_booking(
    booking_id: int = Path(
        description="ID записи, которую нужно отменить (см. GET /bookings)",
        examples=[1],
    ),
) -> None:
    """Удаляет запись по её ID и возвращает слот в статус свободного."""
    booking_index = next(
        (index for index, item in enumerate(BOOKINGS) if item["id"] == booking_id),
        None,
    )
    if booking_index is None:
        raise HTTPException(status_code=404, detail="Запись с указанным ID не найдена")

    # Удаляем запись и снова открываем слот для других студентов
    removed_booking = BOOKINGS.pop(booking_index)
    slot_id = removed_booking["slot_id"]
    for slot in DEFAULT_SLOTS:
        if slot["id"] == slot_id:
            slot["available"] = True
            break

    NOTIFICATIONS.append(
        {
            "event": "booking_cancelled",
            "booking_id": booking_id,
            "client_name": removed_booking["client_name"],
            "status": "sent",
        }
    )


@app.get(
    "/notifications",
    tags=["Отчёты и уведомления"],
    summary="Журнал уведомлений",
)
def list_notifications() -> dict[str, list[dict[str, object]]]:
    """Показывает историю уведомлений о создании и отмене записей."""
    return {"notifications": [dict(item) for item in NOTIFICATIONS]}


@app.get(
    "/reports/workload",
    tags=["Отчёты и уведомления"],
    summary="Отчёт о загрузке преподавателя (только преподаватель)",
    responses={
        200: {"description": "Статистика по общему, занятому и свободному количеству слотов"},
        403: {"description": "Нет прав — отчёт доступен только преподавателю (teacher)"},
    },
)
def teacher_workload_report(
    x_role: str = Depends(_get_role),
) -> dict[str, object]:
    """Подсчитывает количество слотов и процент загрузки преподавателя."""
    _require_teacher(x_role)
    total = len(DEFAULT_SLOTS)
    booked = sum(1 for slot in DEFAULT_SLOTS if not slot["available"])
    free = total - booked
    load_percent = round((booked / total) * 100, 1) if total > 0 else 0.0
    return {
        "total_slots": total,
        "booked_slots": booked,
        "free_slots": free,
        "load_percent": load_percent,
    }