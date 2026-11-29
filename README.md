# Consultation Booking Service

REST API сервис для записи студентов на консультации к преподавателям, разработанный на **FastAPI** и **Pydantic**.

## Функциональность
- Просмотр доступных и занятых временных слотов (`GET /slots`).
- Добавление новых слотов консультаций преподавателем (`POST /slots`).
- Запись студентов на свободные слоты с проверкой конфликтов (`POST /bookings`) и отмена записи с автоматическим освобождением слота (`DELETE /bookings/{booking_id}`).
- Разграничение прав доступа по HTTP-заголовку `X-Role` (`teacher` / `student`).
- Журнал уведомлений о создании и отмене записей (`GET /notifications`).
- Отчёт о текущей загрузке преподавателя (`GET /reports/workload`).

## Стек технологий
- Python 3.12+
- FastAPI, Uvicorn, Pydantic v2
- Pytest, Pylint, GitHub Actions (CI)

## Быстрый запуск
```bash
git clone https://github.com/lapsinivan8011/consultation-booking.git
cd consultation-booking
python -m venv .venv
source .venv/bin/activate  # для Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn src.main:app --reload
```
После запуска интерактивная документация Swagger UI доступна по адресу: `http://127.0.0.1:8000/docs`.

## Запуск тестов
```bash
pytest
```
