from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List

from models import Booking, Guest, Payment, Room


class BookingServiceInterface(ABC):
    @abstractmethod
    def find_available_rooms(self, dates: str, category: str) -> List[Room]:
        ...

    @abstractmethod
    def create_booking(self, guest: Guest, room: Room, dates: str, card: str) -> Booking:
        ...

    @abstractmethod
    def cancel_booking(self, booking_id: int) -> None:
        ...

    @abstractmethod
    def register_check_in(self, booking_id: int) -> None:
        ...

    @abstractmethod
    def register_check_out(self, booking_id: int) -> None:
        ...


class KeyIssuingService(ABC):
    @abstractmethod
    def issue_key(self, room_id: int, guest: Guest) -> str:
        ...


class PricingStrategy(ABC):
    @abstractmethod
    def calculate_price(self, room: Room, dates: str) -> float:
        ...


class PaymentGateway(ABC):
    @abstractmethod
    def process_payment(self, amount: float, card: str) -> Payment:
        ...
