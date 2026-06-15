"""
Tests for the reservation management module.
"""

import types
import sys
import pytest
from src.reservation import ReservationManager, ReservationStep, ReservationData, VEHICLE_TYPES, ZONES


class TestReservationData:
    def test_is_complete_all_fields(self):
        data = ReservationData(
            name="John",
            surname="Doe",
            car_number="ABC123",
            vehicle_type="Standard Vehicle",
            start_date="2026-06-01",
            start_time="09:00",
            end_date="2026-06-01",
            end_time="18:00",
            zone="Zone A - Ground Floor (Standard)",
            parking_slot="A-01",
            price=1890.0,
        )
        assert data.is_complete() is True

    def test_is_complete_missing_field(self):
        data = ReservationData(
            name="John",
            surname="Doe",
            car_number="ABC123",
            vehicle_type="Standard Vehicle",
        )
        assert data.is_complete() is False

    def test_to_dict(self):
        data = ReservationData(name="John", surname="Doe", car_number="XYZ")
        d = data.to_dict()
        assert isinstance(d, dict)
        assert d["name"] == "John"
        assert d["surname"] == "Doe"
        assert d["car_number"] == "XYZ"

    def test_summary_format(self):
        data = ReservationData(
            name="Jane",
            surname="Smith",
            car_number="DEF456",
            vehicle_type="SUV / Large Vehicle",
            start_date="2026-06-01",
            start_time="10:00",
            end_date="2026-06-02",
            end_time="20:00",
            zone="Zone E",
            parking_slot="E-02",
        )
        summary = data.summary()
        assert "Jane Smith" in summary
        assert "DEF456" in summary
        assert "2026-06-01" in summary
        assert "E-02" in summary


class TestReservationManager:
    def setup_method(self):
        self.manager = ReservationManager()

    def test_initial_state_idle(self):
        assert self.manager.step == ReservationStep.IDLE
        assert self.manager.is_active() is False

    def test_start_moves_to_collect_name(self):
        msg = self.manager.start()
        assert self.manager.step == ReservationStep.COLLECT_NAME
        assert self.manager.is_active() is True
        assert "name" in msg.lower()

    def test_full_happy_path(self):
        # Stub storage persistence to keep this flow test deterministic.
        fake_storage = types.ModuleType("src.storage")
        fake_storage.save_reservation = lambda _data: "RES-TEST"
        sys.modules["src.storage"] = fake_storage

        self.manager.start()

        # Name
        msg = self.manager.process_input("John")
        assert self.manager.step == ReservationStep.COLLECT_SURNAME

        # Surname
        msg = self.manager.process_input("Doe")
        assert self.manager.step == ReservationStep.COLLECT_CAR_NUMBER
        assert "John Doe" in msg

        # Car number
        msg = self.manager.process_input("ABC 1234")
        assert self.manager.step == ReservationStep.COLLECT_VEHICLE_TYPE

        # Vehicle type
        msg = self.manager.process_input("1")
        assert self.manager.step == ReservationStep.COLLECT_START_DATE

        # Start date
        msg = self.manager.process_input("2026-06-01")
        assert self.manager.step == ReservationStep.COLLECT_START_TIME

        # Start time
        msg = self.manager.process_input("09:00")
        assert self.manager.step == ReservationStep.COLLECT_END_DATE

        # End date
        msg = self.manager.process_input("2026-06-01")
        assert self.manager.step == ReservationStep.COLLECT_END_TIME

        # End time
        msg = self.manager.process_input("18:00")
        assert self.manager.step == ReservationStep.COLLECT_ZONE

        # Zone
        msg = self.manager.process_input("A")
        assert self.manager.step == ReservationStep.COLLECT_SLOT

        # Slot
        msg = self.manager.process_input("A-01")
        assert self.manager.step == ReservationStep.CONFIRM
        assert "John Doe" in msg

        # Confirm
        msg = self.manager.process_input("confirm")
        assert self.manager.step == ReservationStep.SUBMITTED
        assert "successfully submitted" in msg.lower()

    def test_invalid_name_rejected(self):
        self.manager.start()
        msg = self.manager.process_input("J")  # Too short
        assert self.manager.step == ReservationStep.COLLECT_NAME  # Still on same step
        assert "valid" in msg.lower()

    def test_invalid_surname_rejected(self):
        self.manager.start()
        self.manager.process_input("John")
        msg = self.manager.process_input("D")
        assert self.manager.step == ReservationStep.COLLECT_SURNAME
        assert "valid" in msg.lower()

    def test_invalid_car_number_rejected(self):
        self.manager.start()
        self.manager.process_input("John")
        self.manager.process_input("Doe")
        msg = self.manager.process_input("AB")  # Too short
        assert self.manager.step == ReservationStep.COLLECT_CAR_NUMBER
        assert "valid" in msg.lower()

    def test_invalid_vehicle_type_rejected(self):
        self.manager.start()
        self.manager.process_input("John")
        self.manager.process_input("Doe")
        self.manager.process_input("ABC123")
        msg = self.manager.process_input("9")  # Invalid option
        assert self.manager.step == ReservationStep.COLLECT_VEHICLE_TYPE

    def test_invalid_date_rejected(self):
        self.manager.start()
        self.manager.process_input("John")
        self.manager.process_input("Doe")
        self.manager.process_input("ABC123")
        self.manager.process_input("1")
        msg = self.manager.process_input("01-06-2026")  # Wrong format
        assert self.manager.step == ReservationStep.COLLECT_START_DATE

    def test_end_date_before_start_rejected(self):
        self.manager.start()
        self.manager.process_input("John")
        self.manager.process_input("Doe")
        self.manager.process_input("ABC123")
        self.manager.process_input("1")
        self.manager.process_input("2026-06-10")
        self.manager.process_input("09:00")
        msg = self.manager.process_input("2026-06-05")  # Before start date
        assert self.manager.step == ReservationStep.COLLECT_END_DATE
        assert "before" in msg.lower() or "valid" in msg.lower()

    def test_cancel_mid_flow(self):
        self.manager.start()
        self.manager.process_input("John")
        self.manager.process_input("Doe")
        assert self.manager.is_active() is True
        # Cancellation is handled by chatbot layer, but reset works
        self.manager.reset()
        assert self.manager.step == ReservationStep.IDLE
        assert self.manager.is_active() is False

    def test_confirm_cancel_resets(self):
        self.manager.start()
        self.manager.process_input("John")
        self.manager.process_input("Doe")
        self.manager.process_input("ABC123")
        self.manager.process_input("1")
        self.manager.process_input("2026-06-01")
        self.manager.process_input("09:00")
        self.manager.process_input("2026-06-01")
        self.manager.process_input("18:00")
        self.manager.process_input("A")
        self.manager.process_input("A-01")
        msg = self.manager.process_input("cancel")
        assert self.manager.step == ReservationStep.IDLE
        assert "cancel" in msg.lower()

    def test_invalid_any_zone_selection_rejected(self):
        self.manager.start()
        self.manager.process_input("John")
        self.manager.process_input("Doe")
        self.manager.process_input("ABC123")
        self.manager.process_input("1")
        self.manager.process_input("2026-06-01")
        self.manager.process_input("09:00")
        self.manager.process_input("2026-06-01")
        self.manager.process_input("18:00")
        msg = self.manager.process_input("any")
        assert self.manager.step == ReservationStep.COLLECT_ZONE
        assert "valid zone" in msg.lower()

    def test_invalid_slot_rejected(self):
        self.manager.start()
        self.manager.process_input("John")
        self.manager.process_input("Doe")
        self.manager.process_input("ABC123")
        self.manager.process_input("1")
        self.manager.process_input("2026-06-01")
        self.manager.process_input("09:00")
        self.manager.process_input("2026-06-01")
        self.manager.process_input("18:00")
        self.manager.process_input("A")

        msg = self.manager.process_input("B-01")
        assert self.manager.step == ReservationStep.COLLECT_SLOT
        assert "valid slot" in msg.lower()
