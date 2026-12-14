from __future__ import annotations

from models import Booking, Guest, Room, RoomCategory
from services import (
    BOOKING_CHECKED_IN,
    STATUS_BOOKED,
    STATUS_OCCUPIED,
    BasePriceCalculator,
    BankPaymentGateway,
    BookingRepository,
    BookingService,
    PlasticKeyService,
    ReviewService,
    RoomRepository,
)
from ui import (
    AdminPanelWindow,
    BookingConfirmationWindow,
    BookingFormWindow,
    MainWindow,
    ReviewWindow,
    RoomManagementWindow,
    RoomSearchWindow,
    WindowManager,
)


class SystemConfigurator:
    def build_system(self) -> WindowManager:
        room_repository = RoomRepository()
        booking_repository = BookingRepository()
        pricing_strategy = BasePriceCalculator()
        payment_gateway = BankPaymentGateway()
        key_service = PlasticKeyService()
        review_service = ReviewService()
        booking_service = BookingService(
            room_repository,
            booking_repository,
            pricing_strategy,
            payment_gateway,
            key_service,
        )

        self._seed_demo_data(room_repository, booking_repository)

        manager = WindowManager()
        manager.register("main", MainWindow(manager))
        manager.register(
            "search",
            RoomSearchWindow(manager, booking_service, room_repository),
        )
        manager.register("booking", BookingFormWindow(manager, booking_service))
        manager.register("confirmation", BookingConfirmationWindow(manager))
        manager.register(
            "admin",
            AdminPanelWindow(manager, booking_service, booking_repository),
        )
        manager.register("rooms", RoomManagementWindow(manager, room_repository))
        manager.register(
            "review",
            ReviewWindow(manager, review_service, booking_repository),
        )
        return manager

    def _seed_demo_data(
        self,
        room_repository: RoomRepository,
        booking_repository: BookingRepository,
    ) -> None:
        standard = RoomCategory(
            category_id=1,
            name="Стандарт",
            base_rate_per_night=500.0,
            capacity=2,
        )
        suite = RoomCategory(
            category_id=2,
            name="Люкс",
            base_rate_per_night=950.0,
            capacity=3,
        )

        room101 = Room(
            room_id=101, room_number=101, status=STATUS_BOOKED, category=standard
        )
        room102 = Room(
            room_id=102, room_number=102, status="Свободен", category=standard
        )
        room204 = Room(
            room_id=204, room_number=204, status=STATUS_OCCUPIED, category=suite
        )
        room205 = Room(room_id=205, room_number=205, status="Свободен", category=suite)
        for room in (room101, room102, room204, room205):
            room_repository.add_room(room)

        guest1 = Guest(
            guest_id=1,
            full_name="Иванов И.И.",
            phone="+375 29 111-11-11",
            email="ivanov@example.com",
        )
        guest2 = Guest(
            guest_id=2,
            full_name="Петров А.С.",
            phone="+375 29 222-22-22",
            email="petrov@example.com",
        )
        booking_repository.save_booking(
            Booking(
                booking_id=4821,
                check_in_date="15.11.2026",
                check_out_date="20.11.2026",
                total_cost=2500.0,
                booking_status=STATUS_BOOKED,
                room=room101,
                guest=guest1,
            )
        )
        booking_repository.save_booking(
            Booking(
                booking_id=4819,
                check_in_date="14.11.2026",
                check_out_date="18.11.2026",
                total_cost=3800.0,
                booking_status=BOOKING_CHECKED_IN,
                room=room204,
                guest=guest2,
            )
        )
