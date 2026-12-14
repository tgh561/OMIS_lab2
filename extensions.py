from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Optional

from interfaces import BookingServiceInterface, KeyIssuingService, PricingStrategy
from models import Booking, Guest, Room
from services import RoomRepository, count_nights


class ExternalAggregatorInterface(ABC):
    @abstractmethod
    def update_room_quota(self, room_id: int, status: str) -> bool:
        ...


class OstrovokAdapter(ExternalAggregatorInterface):
    def __init__(self, ostrovok_key: str = "", auth_token: str = "") -> None:
        self.ostrovok_key = ostrovok_key
        self.auth_token = auth_token

    def update_room_quota(self, room_id: int, status: str) -> bool:
        return True


class BookingComAdapter(ExternalAggregatorInterface):
    def __init__(self, booking_key: str = "", auth_token: str = "") -> None:
        self.booking_key = booking_key
        self.auth_token = auth_token

    def update_room_quota(self, room_id: int, status: str) -> bool:
        return True


class AggregatorSyncBookingService(BookingServiceInterface):
    def __init__(
        self,
        base_service: BookingServiceInterface,
        external_aggregators: Optional[List[ExternalAggregatorInterface]] = None,
    ) -> None:
        self.base_service = base_service
        self.external_aggregators = external_aggregators or []

    def notify_aggregators(self, room_id: int, status: str) -> None:
        for aggregator in self.external_aggregators:
            aggregator.update_room_quota(room_id, status)

    def find_available_rooms(self, dates: str, category: str) -> List[Room]:
        return self.base_service.find_available_rooms(dates, category)

    def create_booking(
        self, guest: Guest, room: Room, dates: str, card: str
    ) -> Booking:
        booking = self.base_service.create_booking(guest, room, dates, card)
        self.notify_aggregators(room.room_id, "Забронирован")
        return booking

    def cancel_booking(self, booking_id: int) -> None:
        self.base_service.cancel_booking(booking_id)
        self.notify_aggregators(booking_id, "Свободен")

    def register_check_in(self, booking_id: int) -> None:
        self.base_service.register_check_in(booking_id)
        self.notify_aggregators(booking_id, "Занят")

    def register_check_out(self, booking_id: int) -> None:
        self.base_service.register_check_out(booking_id)
        self.notify_aggregators(booking_id, "На уборке")


@dataclass
class SeasonalityCoefficient:
    season_name: str
    price_multiplier: float


class DemandLoadAnalyzer:
    def __init__(
        self,
        room_repository: Optional[RoomRepository] = None,
        seasonality_coefficients: Optional[List[SeasonalityCoefficient]] = None,
    ) -> None:
        self.room_repository = room_repository
        self.seasonality_coefficients = seasonality_coefficients or []

    def calculate_occupancy_percent(self, dates: str) -> float:
        if not self.room_repository or not self.room_repository.rooms:
            return 0.0
        occupied = sum(
            1 for room in self.room_repository.rooms if room.status != "Свободен"
        )
        return round(100 * occupied / len(self.room_repository.rooms), 2)

    def get_final_multiplier(self, dates: str) -> float:
        if not self.seasonality_coefficients:
            return 1.0
        multiplier = 1.0
        for coefficient in self.seasonality_coefficients:
            multiplier *= coefficient.price_multiplier
        return round(multiplier, 2)


class DynamicPriceCalculator(PricingStrategy):
    def __init__(self, demand_analyzer: DemandLoadAnalyzer) -> None:
        self.demand_analyzer = demand_analyzer

    def calculate_price(self, room: Room, dates: str) -> float:
        base_price = room.category.base_rate_per_night * count_nights(dates)
        return round(base_price * self.demand_analyzer.get_final_multiplier(dates), 2)


@dataclass
class MobileKey:
    crypto_token: str
    valid_until: str


class MobileKeyService(KeyIssuingService):
    def __init__(self) -> None:
        self.sent_keys: dict[str, MobileKey] = {}

    def issue_key(self, room_id: int, guest: Guest) -> str:
        key = self.generate_nfc_token(room_id)
        self.send_key_to_app(guest.phone, key)
        return key.crypto_token

    def generate_nfc_token(self, room_id: int) -> MobileKey:
        return MobileKey(
            crypto_token=f"NFC-{room_id:03d}-{uuid.uuid4().hex[:8].upper()}",
            valid_until=(datetime.now() + timedelta(days=7)).strftime("%d.%m.%Y"),
        )

    def send_key_to_app(self, phone: str, key: MobileKey) -> bool:
        self.sent_keys[phone] = key
        return True
