from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Guest:
    guest_id: int
    full_name: str
    phone: str
    email: str


@dataclass
class Employee:
    employee_id: int
    full_name: str
    position: str


@dataclass
class Review:
    review_id: int
    comment_text: str
    rating: int
    author: Optional[Guest] = None


@dataclass
class RoomCategory:
    category_id: int
    name: str
    base_rate_per_night: float
    capacity: int


@dataclass
class Room:
    room_id: int
    room_number: int
    status: str
    category: RoomCategory


@dataclass
class Payment:
    payment_id: int
    amount: float
    transaction_date: str
    payment_status: str


@dataclass
class Booking:
    booking_id: int
    check_in_date: str
    check_out_date: str
    total_cost: float
    booking_status: str
    room: Room
    payment_receipt: Optional[Payment] = None
    guest: Optional[Guest] = None
