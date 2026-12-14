from __future__ import annotations

from datetime import date, timedelta
from typing import Dict, List, Optional

import streamlit as st

from models import Booking, Guest, Review, Room, RoomCategory
from services import (
    BookingRepository,
    BookingService,
    ReviewService,
    RoomRepository,
    count_nights,
)


def format_money(amount: float) -> str:
    return f"{amount:,.0f} BYN".replace(",", " ")


def set_flash(kind: str, text: str) -> None:
    st.session_state["_flash"] = (kind, text)


def show_flash() -> None:
    message = st.session_state.pop("_flash", None)
    if message:
        getattr(st, message[0])(message[1])


class MainWindow:
    def __init__(self, manager: "WindowManager") -> None:
        self.manager = manager

    def render(self) -> None:
        st.title("Главное окно")
        st.caption("Система управления отелем")
        if st.button("Подобрать и забронировать номер"):
            self.press_go_to_search()
        if st.button("Оставить отзыв о проживании"):
            self.press_go_to_reviews()
        if st.button("Панель администратора ресепшена"):
            self.press_go_to_admin()
        if st.button("Управление номерным фондом"):
            self.press_go_to_room_management()
        if st.button("Выход"):
            self.press_exit()

    def press_go_to_search(self) -> None:
        self.manager.show_search_window()

    def press_go_to_admin(self) -> None:
        self.manager.show_admin_panel()

    def press_go_to_room_management(self) -> None:
        self.manager.show_room_management()

    def press_go_to_reviews(self) -> None:
        self.manager.show_review_window()

    def press_exit(self) -> None:
        st.warning("Работа приложения завершена. Закройте вкладку, чтобы выйти.")
        st.stop()


class RoomSearchWindow:
    def __init__(
        self,
        manager: "WindowManager",
        booking_service: BookingService,
        room_repository: RoomRepository,
    ) -> None:
        self.manager = manager
        self.booking_service = booking_service
        self.room_repository = room_repository
        self.found_rooms: List[Room] = []
        self.dates: str = ""
        self.category: str = ""
        self.search_performed: bool = False

    def render(self) -> None:
        st.title("Поиск и подбор номера")
        st.caption("Система управления отелем")

        column1, column2, column3 = st.columns(3)
        check_in = column1.date_input("Дата заезда", value=date.today(), key="search_check_in")
        check_out = column2.date_input(
            "Дата выезда", value=date.today() + timedelta(days=1), key="search_check_out"
        )
        category = column3.selectbox(
            "Категория номера", self._categories(), key="search_category"
        )

        if st.button("Подобрать номер"):
            self.press_find_room(f"{check_in:%d.%m.%Y}|{check_out:%d.%m.%Y}", category)

        if self.found_rooms:
            nights = count_nights(self.dates)
            rows = [
                {
                    "Номер": room.room_number,
                    "Категория": room.category.name,
                    "Вместимость": room.category.capacity,
                    "Статус": room.status,
                    "Стоимость за период": format_money(
                        room.category.base_rate_per_night * nights
                    ),
                }
                for room in self.found_rooms
            ]
            st.table(rows)
            room_id = st.selectbox(
                "Выберите номер",
                [room.room_id for room in self.found_rooms],
                format_func=lambda value: (
                    f"Номер {self._find_by_id(value).room_number} "
                    f"({self._find_by_id(value).category.name})"
                ),
                key="search_choice",
            )
            if st.button("Забронировать выбранный номер"):
                self.select_room(self._find_by_id(room_id))
        elif self.search_performed:
            st.info("Подходящих свободных номеров нет.")

        if st.button("Назад"):
            self.press_back()

    def _categories(self) -> List[str]:
        names = sorted({room.category.name for room in self.room_repository.rooms})
        return ["Все"] + names

    def _find_by_id(self, room_id: int) -> Room:
        return next(room for room in self.found_rooms if room.room_id == room_id)

    def press_find_room(self, dates: str, category: str) -> None:
        try:
            count_nights(dates)
        except ValueError as error:
            st.error(str(error))
            return
        self.dates = dates
        self.category = category
        self.found_rooms = self.booking_service.find_available_rooms(dates, category)
        self.search_performed = True

    def select_room(self, room: Room) -> None:
        amount = room.category.base_rate_per_night * count_nights(self.dates)
        self.manager.show_booking_form(room, self.dates, amount)

    def press_back(self) -> None:
        self.manager.show_main_window()


class BookingFormWindow:
    def __init__(
        self, manager: "WindowManager", booking_service: BookingService
    ) -> None:
        self.manager = manager
        self.booking_service = booking_service
        self.room: Optional[Room] = None
        self.dates: str = ""
        self.amount: float = 0.0
        self.error: str = ""

    def open_booking_form(self, room: Room, dates: str, amount: float) -> None:
        self.room = room
        self.dates = dates
        self.amount = amount
        self.error = ""

    def render(self) -> None:
        st.title("Оформление и оплата бронирования")
        st.caption("Система управления отелем")
        if self.room is None:
            st.info("Сначала выберите номер в окне поиска.")
            if st.button("На главную"):
                self.press_cancel()
            return

        column1, column2 = st.columns(2)
        with column1:
            st.subheader("Данные гостя")
            full_name = st.text_input("ФИО гостя", key="booking_full_name")
            phone = st.text_input("Телефон", key="booking_phone")
            email = st.text_input("Email", key="booking_email")
        with column2:
            st.subheader("Оплата")
            st.markdown(
                f"**Номер {self.room.room_number} — {self.room.category.name} | "
                f"Итого: {format_money(self.amount)}**"
            )
            card = st.text_input("Номер карты", key="booking_card")
            st.text_input("Срок действия", placeholder="ММ/ГГ", key="booking_expiry")
            st.text_input("CVC", type="password", key="booking_cvc")

        if self.error:
            st.error(self.error)

        column3, column4 = st.columns(2)
        if column3.button("Отмена"):
            self.press_cancel()
        if column4.button("Оплатить и забронировать"):
            guest = Guest(
                guest_id=self._next_guest_id(),
                full_name=full_name,
                phone=phone,
                email=email,
            )
            self.press_pay_and_book(guest, card)

    def _next_guest_id(self) -> int:
        ids = [
            booking.guest.guest_id
            for booking in self.booking_service.booking_repository.bookings
            if booking.guest is not None
        ]
        return max(ids or [0]) + 1

    def press_pay_and_book(self, guest: Guest, card: str) -> None:
        if not all(
            [
                guest.full_name.strip(),
                guest.phone.strip(),
                guest.email.strip(),
                card.strip(),
            ]
        ):
            self.error = "Заполните данные гостя и номер карты."
            st.rerun()
            return
        try:
            booking = self.booking_service.create_booking(
                guest, self.room, self.dates, card
            )
        except ValueError as error:
            self.error = f"Ошибка оплаты: {error}"
            st.rerun()
            return
        self.manager.show_confirmation(booking)

    def press_cancel(self) -> None:
        self.manager.show_main_window()


class BookingConfirmationWindow:
    def __init__(self, manager: "WindowManager") -> None:
        self.manager = manager
        self.booking: Optional[Booking] = None

    def show_voucher(self, booking: Booking) -> None:
        self.booking = booking

    def render(self) -> None:
        st.title("Подтверждение бронирования")
        st.caption("Система управления отелем")
        if self.booking is not None:
            booking = self.booking
            st.success(f"Бронирование №{booking.booking_id} подтверждено")
            st.write(
                f"Номер: {booking.room.room_number} ({booking.room.category.name})"
            )
            st.write(f"Даты: {booking.check_in_date} — {booking.check_out_date}")
            st.write(
                f"Статус: {booking.booking_status} | "
                f"Оплачено: {format_money(booking.total_cost)}"
            )
        else:
            st.info("Бронирование не выбрано.")
        if st.button("Вернуться на главную"):
            self.press_go_home()

    def press_go_home(self) -> None:
        self.manager.show_main_window()


class AdminPanelWindow:
    def __init__(
        self,
        manager: "WindowManager",
        booking_service: BookingService,
        booking_repository: BookingRepository,
    ) -> None:
        self.manager = manager
        self.booking_service = booking_service
        self.booking_repository = booking_repository
        self.query: str = ""

    def render(self) -> None:
        show_flash()
        st.title("Панель администратора ресепшена")
        query = st.text_input(
            "ID бронирования или ФИО гостя", value=self.query, key="admin_query"
        )
        if st.button("Найти"):
            self.query = query.strip()

        bookings = self._filtered_bookings()
        if not bookings:
            st.info("Бронирования не найдены.")
        else:
            st.table(
                [
                    {
                        "ID Брони": booking.booking_id,
                        "Гость": booking.guest.full_name if booking.guest else "—",
                        "Номер": booking.room.room_number,
                        "Даты": f"{booking.check_in_date} - {booking.check_out_date}",
                        "Статус": booking.booking_status,
                    }
                    for booking in bookings
                ]
            )
            booking_id = st.selectbox(
                "Выберите бронирование",
                [booking.booking_id for booking in bookings],
                key="admin_choice",
            )
            column1, column2, column3 = st.columns(3)
            if column1.button("Заселить гостя (Check-in)"):
                self.press_check_in(booking_id)
            if column2.button("Выселить гостя (Check-out)"):
                self.press_check_out(booking_id)
            if column3.button("Отменить бронь"):
                self.press_cancel_booking(booking_id)

        if st.button("На главную"):
            self.press_go_home()

    def _filtered_bookings(self) -> List[Booking]:
        bookings = self.booking_repository.bookings
        if not self.query:
            return bookings
        query = self.query.lower()
        result = []
        for booking in bookings:
            full_name = (booking.guest.full_name if booking.guest else "").lower()
            if query in full_name or query == str(booking.booking_id):
                result.append(booking)
        return result

    def _execute(self, action, booking_id: int) -> None:
        try:
            action(booking_id)
            set_flash("success", f"Бронирование №{booking_id} обновлено.")
        except ValueError as error:
            set_flash("error", str(error))
        st.rerun()

    def press_check_in(self, booking_id: int) -> None:
        self._execute(self.booking_service.register_check_in, booking_id)

    def press_check_out(self, booking_id: int) -> None:
        self._execute(self.booking_service.register_check_out, booking_id)

    def press_cancel_booking(self, booking_id: int) -> None:
        self._execute(self.booking_service.cancel_booking, booking_id)

    def press_go_home(self) -> None:
        self.manager.show_main_window()


class RoomManagementWindow:
    def __init__(
        self, manager: "WindowManager", room_repository: RoomRepository
    ) -> None:
        self.manager = manager
        self.room_repository = room_repository

    def render(self) -> None:
        show_flash()
        st.title("Управление номерным фондом")
        categories = self._categories()

        st.subheader("Добавить физический номер")
        if categories:
            column1, column2 = st.columns(2)
            room_number = column1.number_input(
                "Номер комнаты", min_value=1, step=1, key="management_room_number"
            )
            category = column2.selectbox(
                "Категория",
                list(categories.values()),
                format_func=lambda item: item.name,
                key="management_category",
            )
            if st.button("Добавить номер"):
                self.press_add_room(int(room_number), categories[category.category_id])
        else:
            st.info("Сначала добавьте хотя бы один номер вместе с категорией.")

        st.divider()
        st.subheader("Изменить базовый тариф")
        if categories:
            category2 = st.selectbox(
                "Категория номера",
                list(categories.values()),
                format_func=lambda item: (
                    f"{item.name} (текущий тариф: {format_money(item.base_rate_per_night)})"
                ),
                key="management_rate_category",
            )
            price = st.number_input(
                "Новая стоимость за сутки (BYN)",
                min_value=0.0,
                step=50.0,
                key="management_price",
            )
            if st.button("Сохранить тариф"):
                self.press_change_rate(category2.category_id, float(price))

        st.divider()
        st.subheader("Номерной фонд")
        st.table(
            [
                {
                    "Номер": room.room_number,
                    "Категория": room.category.name,
                    "Вместимость": room.category.capacity,
                    "Статус": room.status,
                    "Тариф за сутки": format_money(room.category.base_rate_per_night),
                }
                for room in self.room_repository.rooms
            ]
        )

        if st.button("На главную"):
            self.press_go_home()

    def _categories(self) -> Dict[int, RoomCategory]:
        categories: Dict[int, RoomCategory] = {}
        for room in self.room_repository.rooms:
            categories[room.category.category_id] = room.category
        return categories

    def press_add_room(self, number: int, category: RoomCategory) -> None:
        try:
            self.room_repository.add_room(
                Room(
                    room_id=0,
                    room_number=number,
                    status="Свободен",
                    category=category,
                )
            )
            set_flash("success", f"Номер {number} добавлен.")
        except ValueError as error:
            set_flash("error", str(error))
        st.rerun()

    def press_change_rate(self, category_id: int, price: float) -> None:
        updated = False
        for room in self.room_repository.rooms:
            if room.category.category_id == category_id:
                room.category.base_rate_per_night = price
                updated = True
        if updated:
            set_flash("success", f"Тариф категории обновлён: {format_money(price)}.")
        else:
            set_flash("error", "Категория не найдена.")
        st.rerun()

    def press_go_home(self) -> None:
        self.manager.show_main_window()


class ReviewWindow:
    def __init__(
        self,
        manager: "WindowManager",
        review_service: ReviewService,
        booking_repository: BookingRepository,
    ) -> None:
        self.manager = manager
        self.review_service = review_service
        self.booking_repository = booking_repository
        self.booking_id_text: str = ""

    def render(self) -> None:
        show_flash()
        st.title("Оставить отзыв о проживании")
        self.booking_id_text = st.text_input(
            "ID бронирования", value=self.booking_id_text, key="review_booking_id"
        )
        rating = st.slider("Оценка (1-5)", min_value=1, max_value=5, value=5, key="review_rating")
        text = st.text_area("Текст комментария", key="review_text")
        column1, column2 = st.columns(2)
        if column1.button("Отправить отзыв"):
            self.press_submit_review(text, rating)
        if column2.button("На главную"):
            self.press_go_home()

    def press_submit_review(self, text: str, rating: int) -> None:
        if not text.strip():
            set_flash("error", "Введите текст отзыва.")
            st.rerun()
            return
        author: Optional[Guest] = None
        if self.booking_id_text.strip().isdigit():
            try:
                author = self.booking_repository.find_booking_by_id(
                    int(self.booking_id_text)
                ).guest
            except ValueError:
                author = None
        self.review_service.save_review(
            Review(
                review_id=0,
                comment_text=text.strip(),
                rating=rating,
                author=author,
            )
        )
        set_flash("success", "Спасибо, отзыв сохранён!")
        st.rerun()

    def press_go_home(self) -> None:
        self.manager.show_main_window()


class WindowManager:
    def __init__(self) -> None:
        self.windows: Dict[str, object] = {}
        self.current = "main"

    def register(self, key: str, window: object) -> None:
        self.windows[key] = window

    def show_main_window(self) -> None:
        self.current = "main"
        st.rerun()

    def show_search_window(self) -> None:
        self.current = "search"
        st.rerun()

    def show_booking_form(self, room: Room, dates: str = "", amount: float = 0.0) -> None:
        window = self.windows["booking"]
        window.open_booking_form(room, dates, amount)
        self.current = "booking"
        st.rerun()

    def show_confirmation(self, booking: Booking) -> None:
        window = self.windows["confirmation"]
        window.show_voucher(booking)
        self.current = "confirmation"
        st.rerun()

    def show_admin_panel(self) -> None:
        self.current = "admin"
        st.rerun()

    def show_room_management(self) -> None:
        self.current = "rooms"
        st.rerun()

    def show_review_window(self) -> None:
        self.current = "review"
        st.rerun()

    def render(self) -> None:
        window = self.windows.get(self.current) or self.windows["main"]
        window.render()
