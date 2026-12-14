from __future__ import annotations

import re
import uuid
from datetime import datetime
from typing import List

from interfaces import (
    BookingServiceInterface,
    KeyIssuingService,
    PaymentGateway,
    PricingStrategy,
)
from models import Booking, Guest, Payment, Review, Room

STATUS_AVAILABLE = "Свободен"
STATUS_BOOKED = "Забронирован"
STATUS_OCCUPIED = "Занят"
STATUS_CLEANING = "На уборке"

BOOKING_CHECKED_IN = "Проживает"
BOOKING_COMPLETED = "Завершено"
BOOKING_CANCELLED = "Отменено"

PAYMENT_SUCCESS = "Успешно"
PAYMENT_DECLINED = "Отклонено"

DATE_FORMATS = ("%d.%m.%Y", "%Y-%m-%d")


def parse_date(value: str) -> datetime:
    value = value.strip()
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(value, date_format)
        except ValueError:
            continue
    raise ValueError(f"Непонятный формат даты: {value!r}")


def parse_dates(dates: str) -> tuple[str, str]:
    for separator in ("|", " - ", " – ", "—"):
        if separator in dates:
            check_in, check_out = dates.split(separator, 1)
            return check_in.strip(), check_out.strip()
    raise ValueError("Ожидались даты в виде «заезд - выезд»")


def count_nights(dates: str) -> int:
    check_in, check_out = parse_dates(dates)
    nights = (parse_date(check_out) - parse_date(check_in)).days
    if nights <= 0:
        raise ValueError("Дата выезда должна быть позже даты заезда")
    return nights


class RoomRepository:
    def __init__(self) -> None:
        self.rooms: List[Room] = []

    def get_available_rooms(self, dates: str, category: str) -> List[Room]:
        category = (category or "").strip()
        return [
            room
            for room in self.rooms
            if room.status == STATUS_AVAILABLE
            and (category in ("", "Все", "Любая") or room.category.name == category)
        ]

    def add_room(self, room: Room) -> None:
        if any(existing.room_number == room.room_number for existing in self.rooms):
            raise ValueError(f"Номер {room.room_number} уже есть в фонде")
        if not room.room_id:
            room.room_id = self.next_id()
        self.rooms.append(room)

    def update_room_status(self, room_id: int, status: str) -> None:
        self.get_by_id(room_id).status = status

    def confirm_cleaning(self, room_id: int) -> None:
        self.update_room_status(room_id, STATUS_AVAILABLE)

    def get_by_id(self, room_id: int) -> Room:
        for room in self.rooms:
            if room.room_id == room_id:
                return room
        raise ValueError(f"Номер с ид {room_id} не найден")

    def next_id(self) -> int:
        return max([room.room_id for room in self.rooms] or [100]) + 1


class BookingRepository:
    def __init__(self) -> None:
        self.bookings: List[Booking] = []

    def save_booking(self, booking: Booking) -> Booking:
        self.bookings = [
            item for item in self.bookings if item.booking_id != booking.booking_id
        ]
        self.bookings.append(booking)
        return booking

    def find_booking_by_id(self, booking_id: int) -> Booking:
        for booking in self.bookings:
            if booking.booking_id == booking_id:
                return booking
        raise ValueError(f"Бронирование №{booking_id} не найдено")

    def update_booking_status(self, booking_id: int, status: str) -> None:
        self.find_booking_by_id(booking_id).booking_status = status

    def next_id(self) -> int:
        return max([booking.booking_id for booking in self.bookings] or [4800]) + 1


class BookingService(BookingServiceInterface):
    def __init__(
        self,
        room_repository: RoomRepository,
        booking_repository: BookingRepository,
        pricing_strategy: PricingStrategy,
        payment_gateway: PaymentGateway,
        key_service: KeyIssuingService,
    ) -> None:
        self.room_repository = room_repository
        self.booking_repository = booking_repository
        self.pricing_strategy = pricing_strategy
        self.payment_gateway = payment_gateway
        self.key_service = key_service

    def find_available_rooms(self, dates: str, category: str) -> List[Room]:
        return self.room_repository.get_available_rooms(dates, category)

    def create_booking(
        self, guest: Guest, room: Room, dates: str, card: str
    ) -> Booking:
        check_in, check_out = parse_dates(dates)
        total = self.pricing_strategy.calculate_price(room, dates)
        payment = self.payment_gateway.process_payment(total, card)
        if payment.payment_status != PAYMENT_SUCCESS:
            raise ValueError("Платёж отклонён банком. Проверьте данные карты.")
        booking = Booking(
            booking_id=self.booking_repository.next_id(),
            check_in_date=check_in,
            check_out_date=check_out,
            total_cost=total,
            booking_status=STATUS_BOOKED,
            room=room,
            payment_receipt=payment,
            guest=guest,
        )
        self.room_repository.update_room_status(room.room_id, STATUS_BOOKED)
        return self.booking_repository.save_booking(booking)

    def cancel_booking(self, booking_id: int) -> None:
        booking = self.booking_repository.find_booking_by_id(booking_id)
        self.booking_repository.update_booking_status(booking_id, BOOKING_CANCELLED)
        self.room_repository.update_room_status(booking.room.room_id, STATUS_AVAILABLE)

    def register_check_in(self, booking_id: int) -> None:
        booking = self.booking_repository.find_booking_by_id(booking_id)
        self.booking_repository.update_booking_status(booking_id, BOOKING_CHECKED_IN)
        self.room_repository.update_room_status(booking.room.room_id, STATUS_OCCUPIED)
        if booking.guest is not None:
            self.key_service.issue_key(booking.room.room_id, booking.guest)

    def register_check_out(self, booking_id: int) -> None:
        booking = self.booking_repository.find_booking_by_id(booking_id)
        self.booking_repository.update_booking_status(booking_id, BOOKING_COMPLETED)
        self.room_repository.update_room_status(booking.room.room_id, STATUS_CLEANING)


class BasePriceCalculator(PricingStrategy):
    def calculate_price(self, room: Room, dates: str) -> float:
        return round(room.category.base_rate_per_night * count_nights(dates), 2)


class PlasticKeyService(KeyIssuingService):
    def __init__(self) -> None:
        self.issued_keys: dict[int, str] = {}

    def issue_key(self, room_id: int, guest: Guest) -> str:
        key = f"KEY-{room_id:03d}-{uuid.uuid4().hex[:6].upper()}"
        self.issued_keys[room_id] = key
        return key


class BankPaymentGateway(PaymentGateway):
    def __init__(self) -> None:
        self._next_id = 1

    def process_payment(self, amount: float, card: str) -> Payment:
        digits = re.sub(r"\D", "", card or "")
        status = PAYMENT_SUCCESS if len(digits) >= 16 else PAYMENT_DECLINED
        payment = Payment(
            payment_id=self._next_id,
            amount=amount,
            transaction_date=datetime.now().strftime("%d.%m.%Y %H:%M"),
            payment_status=status,
        )
        self._next_id += 1
        return payment


class ReviewService:
    def __init__(self) -> None:
        self.reviews: List[Review] = []

    def save_review(self, review: Review) -> None:
        review.review_id = len(self.reviews) + 1
        self.reviews.append(review)

    def get_reviews(self) -> List[Review]:
        return list(self.reviews)
