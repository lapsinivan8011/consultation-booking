"""Простой оконный клиент (tkinter) для сервиса записи на консультации."""

import json
import tkinter as tk
from tkinter import ttk
import urllib.error
import urllib.request

# Адрес локального FastAPI-сервера
API_URL = "http://127.0.0.1:8000"


class BookingApp:
    """Главное окно программы, которое общается с FastAPI по HTTP."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Запись на консультации")
        self.root.geometry("820x560")

        # Списки для хранения актуальных данных с сервера
        self.slots_data: list[dict] = []
        self.bookings_data: list[dict] = []

        self._build_ui()
        self.refresh_all()

    def _build_ui(self) -> None:
        """Создаёт и расставляет все элементы окна."""
        # --- Верхняя панель: выбор роли и кнопка обновления ---
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill="x")

        ttk.Label(top, text="Текущая роль:", font=("Segoe UI", 10, "bold")).pack(side="left")
        self.role_var = tk.StringVar(value="student")
        ttk.Radiobutton(top, text="Студент (student)", variable=self.role_var, value="student").pack(side="left", padx=8)
        ttk.Radiobutton(top, text="Преподаватель (teacher)", variable=self.role_var, value="teacher").pack(side="left", padx=8)
        ttk.Button(top, text="Обновить данные", command=self.refresh_all).pack(side="right")

        # --- Основная сетка из двух колонок ---
        main = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        # === Левая колонка: Слоты и добавление слота ===
        left = ttk.LabelFrame(main, text="1. Слоты консультаций", padding=10)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self.slots_list = tk.Listbox(left, height=10, font=("Segoe UI", 10))
        self.slots_list.pack(fill="both", expand=True)
        # При клике по слоту автоматически подставляем его ID в поле записи
        self.slots_list.bind("<<ListboxSelect>>", self._on_slot_select)

        add_frame = ttk.Frame(left, padding=(0, 8, 0, 0))
        add_frame.pack(fill="x")
        ttk.Label(add_frame, text="Время (напр. 16:00):").pack(side="left")
        self.time_entry = ttk.Entry(add_frame, width=12)
        self.time_entry.pack(side="left", padx=6)
        ttk.Button(add_frame, text="Добавить слот", command=self.create_slot).pack(side="left")

        # === Правая колонка: Запись, список записей и отчёт ===
        right = ttk.Frame(main)
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        # Блок записи на консультацию
        book_box = ttk.LabelFrame(right, text="2. Записаться на слот", padding=10)
        book_box.pack(fill="x", pady=(0, 8))

        row1 = ttk.Frame(book_box)
        row1.pack(fill="x", pady=2)
        ttk.Label(row1, text="ID слота:", width=14).pack(side="left")
        self.slot_id_entry = ttk.Entry(row1)
        self.slot_id_entry.pack(side="left", fill="x", expand=True)

        row2 = ttk.Frame(book_box)
        row2.pack(fill="x", pady=2)
        ttk.Label(row2, text="Имя студента:", width=14).pack(side="left")
        self.name_entry = ttk.Entry(row2)
        self.name_entry.pack(side="left", fill="x", expand=True)

        ttk.Button(book_box, text="Записаться", command=self.create_booking).pack(anchor="e", pady=(6, 0))

        # Блок активных записей
        bookings_box = ttk.LabelFrame(right, text="3. Активные записи", padding=10)
        bookings_box.pack(fill="both", expand=True, pady=(0, 8))

        self.bookings_list = tk.Listbox(bookings_box, height=5, font=("Segoe UI", 10))
        self.bookings_list.pack(fill="both", expand=True)
        ttk.Button(bookings_box, text="Отменить выбранную запись", command=self.cancel_booking).pack(anchor="e", pady=(6, 0))

        # Блок отчёта преподавателя
        report_box = ttk.LabelFrame(right, text="4. Отчёт о загрузке (только преподаватель)", padding=10)
        report_box.pack(fill="x")

        self.report_label = ttk.Label(report_box, text="Нажмите кнопку, чтобы загрузить статистику.")
        self.report_label.pack(side="left", fill="x", expand=True)
        ttk.Button(report_box, text="Показать отчёт", command=self.load_report).pack(side="right")

        # --- Нижний блок: Журнал уведомлений ---
        notif_box = ttk.LabelFrame(self.root, text="Журнал уведомлений", padding=8)
        notif_box.pack(fill="x", padx=10, pady=(0, 6))
        self.notif_list = tk.Listbox(notif_box, height=4, font=("Segoe UI", 9))
        self.notif_list.pack(fill="x")

        # --- Строка статуса в самом низу (успех зелёным, ошибка красным) ---
        self.status_label = tk.Label(self.root, text="Готово к работе", anchor="w", padx=10, pady=6, font=("Segoe UI", 10, "bold"))
        self.status_label.pack(fill="x")

    # --- Работа с сервером FastAPI ---

    def _request(self, method: str, path: str, body: dict | None = None) -> tuple[bool, int, dict | str]:
        """Отправляет HTTP-запрос на сервер и возвращает (успех, код, данные)."""
        url = f"{API_URL}{path}"
        headers = {"X-Role": self.role_var.get()}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                raw = resp.read().decode("utf-8")
                return True, resp.status, (json.loads(raw) if raw else {})
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8")
            try:
                detail = json.loads(raw).get("detail", raw)
            except json.JSONDecodeError:
                detail = raw
            return False, exc.code, str(detail)
        except urllib.error.URLError:
            return False, 0, "Нет связи с сервером. Запустите uvicorn в терминале!"

    def _set_status(self, message: str, is_error: bool = False) -> None:
        """Показывает понятное сообщение пользователю в нижней строке."""
        color = "#b91c1c" if is_error else "#15803d"
        self.status_label.config(text=message, fg=color)

    # --- Действия по кнопкам ---

    def _on_slot_select(self, _event: tk.Event) -> None:
        """Подставляет ID выбранного слота в поле ввода."""
        selection = self.slots_list.curselection()
        if not selection:
            return
        slot = self.slots_data[selection[0]]
        self.slot_id_entry.delete(0, tk.END)
        self.slot_id_entry.insert(0, str(slot["id"]))

    def refresh_all(self) -> None:
        """Загружает свежие слоты, записи и уведомления с сервера."""
        ok, _, data = self._request("GET", "/slots")
        if not ok:
            self._set_status(f"Ошибка: {data}", is_error=True)
            return
        self.slots_data = data.get("slots", []) if isinstance(data, dict) else []
        self.slots_list.delete(0, tk.END)
        for slot in self.slots_data:
            state = "Свободен" if slot["available"] else "Занят"
            self.slots_list.insert(tk.END, f"Слот #{slot['id']}  |  {slot['time']}  |  {state}")

        ok, _, data = self._request("GET", "/bookings")
        if ok and isinstance(data, dict):
            self.bookings_data = data.get("bookings", [])
            self.bookings_list.delete(0, tk.END)
            for item in self.bookings_data:
                self.bookings_list.insert(
                    tk.END,
                    f"Запись #{item['id']} — Слот #{item['slot_id']} — {item['client_name']}",
                )

        ok, _, data = self._request("GET", "/notifications")
        if ok and isinstance(data, dict):
            events = {"booking_created": "Создана запись", "booking_cancelled": "Отменена запись"}
            self.notif_list.delete(0, tk.END)
            for note in reversed(data.get("notifications", [])):
                title = events.get(note.get("event", ""), "Событие")
                self.notif_list.insert(
                    tk.END,
                    f"{title} #{note.get('booking_id')} — {note.get('client_name')} (отправлено)",
                )

    def create_slot(self) -> None:
        """Отправляет запрос на создание нового слота (для преподавателя)."""
        time_text = self.time_entry.get().strip()
        if not time_text:
            self._set_status("Ошибка: введите время слота (например, 16:00)", is_error=True)
            return
        ok, code, data = self._request("POST", "/slots", {"time": time_text})
        if ok:
            self.time_entry.delete(0, tk.END)
            self._set_status(f"Слот на {time_text} успешно добавлен!")
            self.refresh_all()
        else:
            self._set_status(f"Ошибка ({code}): {data}", is_error=True)

    def create_booking(self) -> None:
        """Отправляет запрос на запись студента на выбранный слот."""
        slot_raw = self.slot_id_entry.get().strip()
        name = self.name_entry.get().strip()
        if not slot_raw.isdigit() or not name:
            self._set_status("Ошибка: укажите числовой ID слота и имя студента", is_error=True)
            return
        ok, code, data = self._request("POST", "/bookings", {"slot_id": int(slot_raw), "client_name": name})
        if ok:
            self.name_entry.delete(0, tk.END)
            self._set_status(f"Студент {name} успешно записан на слот #{slot_raw}!")
            self.refresh_all()
        else:
            self._set_status(f"Ошибка ({code}): {data}", is_error=True)

    def cancel_booking(self) -> None:
        """Отменяет выделенную в списке запись."""
        selection = self.bookings_list.curselection()
        if not selection:
            self._set_status("Ошибка: сначала выберите запись в списке", is_error=True)
            return
        booking_id = self.bookings_data[selection[0]]["id"]
        ok, code, data = self._request("DELETE", f"/bookings/{booking_id}")
        if ok:
            self._set_status(f"Запись #{booking_id} отменена, слот снова свободен!")
            self.refresh_all()
        else:
            self._set_status(f"Ошибка ({code}): {data}", is_error=True)

    def load_report(self) -> None:
        """Запрашивает отчёт о загрузке и открывает подробное окно (только преподаватель)."""
        ok, code, data = self._request("GET", "/reports/workload")
        if ok and isinstance(data, dict):
            # Обновляем краткую сводку в главном окне и подтягиваем свежие списки
            text = (
                f"Всего: {data['total_slots']}  |  "
                f"Занято: {data['booked_slots']} ({data['load_percent']}%)  |  "
                f"Свободно: {data['free_slots']}"
            )
            self.report_label.config(text=text)
            self._set_status("Отчёт о загрузке сформирован")
            self.refresh_all()
            self._open_report_window(data)
        else:
            self.report_label.config(text="Нет доступа к отчёту.")
            self._set_status(f"Ошибка ({code}): {data}", is_error=True)

    def _open_report_window(self, stats: dict) -> None:
        """Открывает отдельное окно с подробным отчётом и таблицей записей."""
        win = tk.Toplevel(self.root)
        win.title("Отчёт о загрузке преподавателя")
        win.geometry("540x400")
        win.transient(self.root)

        # Заголовок и основные цифры
        header = ttk.Frame(win, padding=12)
        header.pack(fill="x")
        ttk.Label(header, text="Сводка по загрузке", font=("Segoe UI", 12, "bold")).pack(anchor="w")

        summary = (
            f"Всего слотов: {stats['total_slots']}    |    "
            f"Занято: {stats['booked_slots']}    |    "
            f"Свободно: {stats['free_slots']}    |    "
            f"Загрузка: {stats['load_percent']}%"
        )
        ttk.Label(header, text=summary, font=("Segoe UI", 10)).pack(anchor="w", pady=(6, 6))

        # Визуальная шкала заполненности расписания
        progress = ttk.Progressbar(header, length=480, mode="determinate", value=stats["load_percent"])
        progress.pack(fill="x")

        # Таблица: кто на какой слот записан
        table_frame = ttk.LabelFrame(win, text="Расписание и записи студентов", padding=10)
        table_frame.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        columns = ("id", "time", "status", "student")
        tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=10)
        tree.heading("id", text="ID")
        tree.heading("time", text="Время")
        tree.heading("status", text="Статус")
        tree.heading("student", text="Студент")

        tree.column("id", width=50, anchor="center")
        tree.column("time", width=90, anchor="center")
        tree.column("status", width=110, anchor="center")
        tree.column("student", width=220, anchor="w")
        tree.pack(fill="both", expand=True)

        # Сопоставляем ID слота с именем студента из активных записей
        booked_by_slot = {b["slot_id"]: b["client_name"] for b in self.bookings_data}
        for slot in self.slots_data:
            status = "Свободен" if slot["available"] else "Занят"
            student = booked_by_slot.get(slot["id"], "—")
            tree.insert("", tk.END, values=(f"#{slot['id']}", slot["time"], status, student))

        ttk.Button(win, text="Закрыть", command=win.destroy).pack(pady=(0, 10))


if __name__ == "__main__":
    window = tk.Tk()
    BookingApp(window)
    window.mainloop()