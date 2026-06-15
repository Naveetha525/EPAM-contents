"""
Reservation management module - handles the multi-step reservation collection flow.
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum


class ReservationStep(str, Enum):
    IDLE = "idle"
    COLLECT_NAME = "collect_name"
    COLLECT_SURNAME = "collect_surname"
    COLLECT_CAR_NUMBER = "collect_car_number"
    COLLECT_VEHICLE_TYPE = "collect_vehicle_type"
    COLLECT_START_DATE = "collect_start_date"
    COLLECT_START_TIME = "collect_start_time"
    COLLECT_END_DATE = "collect_end_date"
    COLLECT_END_TIME = "collect_end_time"
    COLLECT_ZONE = "collect_zone"
    COLLECT_SLOT = "collect_slot"
    CONFIRM = "confirm"
    SUBMITTED = "submitted"


VEHICLE_TYPES = {
    "1": "Standard Vehicle",
    "2": "SUV / Large Vehicle",
    "3": "Motorcycle / Two-Wheeler",
    "4": "Electric Vehicle (EV)",
}

ZONES = {
    "A": "Zone A - Ground Floor (Standard)",
    "B": "Zone B - First Floor (Standard)",
    "C": "Zone C - Second Floor (Compact)",
    "D": "Zone D - Basement Level 1 (Premium Covered)",
    "E": "Zone E - Basement Level 2 (SUV/Large)",
}

PARKING_SLOTS_BY_ZONE = {
    "Zone A - Ground Floor (Standard)": ["A-01", "A-02", "A-03", "A-04", "A-05"],
    "Zone B - First Floor (Standard)": ["B-01", "B-02", "B-03", "B-04", "B-05"],
    "Zone C - Second Floor (Compact)": ["C-01", "C-02", "C-03", "C-04", "C-05"],
    "Zone D - Basement Level 1 (Premium Covered)": ["D-01", "D-02", "D-03", "D-04", "D-05"],
    "Zone E - Basement Level 2 (SUV/Large)": ["E-01", "E-02", "E-03", "E-04", "E-05"],
}


@dataclass
class ReservationData:
    name: str = ""
    surname: str = ""
    car_number: str = ""
    vehicle_type: str = ""
    start_date: str = ""
    start_time: str = ""
    end_date: str = ""
    end_time: str = ""
    zone: str = ""
    parking_slot: str = ""
    price: float = 0.0
    submitted_at: Optional[str] = None
    status: str = "pending"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def is_complete(self) -> bool:
        return all([
            self.name, self.surname, self.car_number, self.vehicle_type,
            self.start_date, self.start_time,
            self.end_date, self.end_time, self.zone, self.parking_slot, self.price > 0
        ])

    def summary(self) -> str:
        return (
            f"**Reservation Summary**\n\n"
            f"- **Name:** {self.name} {self.surname}\n"
            f"- **Vehicle Number:** {self.car_number}\n"
            f"- **Vehicle Type:** {self.vehicle_type}\n"
            f"- **Zone:** {self.zone}\n"
            f"- **Parking Slot:** {self.parking_slot}\n"
            f"- **Start:** {self.start_date} at {self.start_time}\n"
            f"- **End:** {self.end_date} at {self.end_time}\n"
            f"- **Total Price:** ₹{int(self.price):,}\n"
        )


class ReservationManager:
    """Manages the multi-step reservation flow."""

    def __init__(self):
        self.step: ReservationStep = ReservationStep.IDLE
        self.data: ReservationData = ReservationData()

    def is_active(self) -> bool:
        return self.step not in (ReservationStep.IDLE, ReservationStep.SUBMITTED)

    def reset(self):
        self.step = ReservationStep.IDLE
        self.data = ReservationData()

    def start(self) -> str:
        self.reset()
        self.step = ReservationStep.COLLECT_NAME
        return (
            "I'd be happy to help you reserve a parking space! Let's get started.\n\n"
            "**Step 1 of 10:** Please enter your **first name**:"
        )

    def process_input(self, user_input: str) -> str:
        """Process user input at the current reservation step."""
        user_input = user_input.strip()

        if self.step == ReservationStep.COLLECT_NAME:
            return self._handle_name(user_input)
        elif self.step == ReservationStep.COLLECT_SURNAME:
            return self._handle_surname(user_input)
        elif self.step == ReservationStep.COLLECT_CAR_NUMBER:
            return self._handle_car_number(user_input)
        elif self.step == ReservationStep.COLLECT_VEHICLE_TYPE:
            return self._handle_vehicle_type(user_input)
        elif self.step == ReservationStep.COLLECT_START_DATE:
            return self._handle_start_date(user_input)
        elif self.step == ReservationStep.COLLECT_START_TIME:
            return self._handle_start_time(user_input)
        elif self.step == ReservationStep.COLLECT_END_DATE:
            return self._handle_end_date(user_input)
        elif self.step == ReservationStep.COLLECT_END_TIME:
            return self._handle_end_time(user_input)
        elif self.step == ReservationStep.COLLECT_ZONE:
            return self._handle_zone(user_input)
        elif self.step == ReservationStep.COLLECT_SLOT:
            return self._handle_slot(user_input)
        elif self.step == ReservationStep.CONFIRM:
            return self._handle_confirmation(user_input)
        return "Something went wrong. Type 'reserve' to start over."

    def _handle_name(self, value: str) -> str:
        import re
        if len(value) < 2 or not re.match(r"^[A-Za-z\s\-'\.]+$", value):
            return "Please enter a valid first name (letters only, at least 2 characters)."
        self.data.name = value
        self.step = ReservationStep.COLLECT_SURNAME
        return "**Step 2 of 10:** Please enter your **surname**:"

    def _handle_surname(self, value: str) -> str:
        import re
        if len(value) < 2 or not re.match(r"^[A-Za-z\s\-'\.]+$", value):
            return "Please enter a valid surname (letters only, at least 2 characters)."
        self.data.surname = value
        self.step = ReservationStep.COLLECT_CAR_NUMBER
        return (
            f"Thank you, **{self.data.name} {self.data.surname}**!\n\n"
            "**Step 3 of 10:** Please enter your **vehicle registration number** (license plate):"
        )

    def _handle_car_number(self, value: str) -> str:
        import re
        if not re.match(r"^[A-Za-z0-9\s\-]{3,15}$", value):
            return "Please enter a valid vehicle registration number (3-15 alphanumeric characters)."
        self.data.car_number = value.upper()
        self.step = ReservationStep.COLLECT_VEHICLE_TYPE
        options = "\n".join([f"  **{k}** - {v}" for k, v in VEHICLE_TYPES.items()])
        return (
            f"**Step 4 of 10:** Please select your **vehicle type** (enter the number):\n\n{options}"
        )

    def _handle_vehicle_type(self, value: str) -> str:
        if value not in VEHICLE_TYPES:
            options = "\n".join([f"  **{k}** - {v}" for k, v in VEHICLE_TYPES.items()])
            return f"Please enter a valid option (1-4):\n\n{options}"
        self.data.vehicle_type = VEHICLE_TYPES[value]
        self.step = ReservationStep.COLLECT_START_DATE
        return (
            "**Step 5 of 10:** Please enter your **parking start date**.\n\n"
            "Format: **YYYY-MM-DD** (e.g., 2026-06-01)"
        )

    def _handle_start_date(self, value: str) -> str:
        import re
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", value):
            return "Please enter the date in **YYYY-MM-DD** format (e.g., 2026-06-01)."
        try:
            datetime.strptime(value, "%Y-%m-%d")
        except ValueError:
            return "That doesn't seem like a valid date. Please use **YYYY-MM-DD** format."
        self.data.start_date = value
        self.step = ReservationStep.COLLECT_START_TIME
        return (
            "**Step 6 of 10:** Please enter your **parking start time**.\n\n"
            "Format: **HH:MM** (24-hour, e.g., 09:00 or 14:30)"
        )

    def _handle_start_time(self, value: str) -> str:
        import re
        if not re.match(r"^\d{1,2}:\d{2}$", value):
            return "Please enter the time in **HH:MM** format (e.g., 09:00 or 14:30)."
        self.data.start_time = value
        self.step = ReservationStep.COLLECT_END_DATE
        return (
            "**Step 7 of 10:** Please enter your **parking end date**.\n\n"
            "Format: **YYYY-MM-DD** (e.g., 2026-06-02)"
        )

    def _handle_end_date(self, value: str) -> str:
        import re
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", value):
            return "Please enter the date in **YYYY-MM-DD** format (e.g., 2026-06-02)."
        try:
            datetime.strptime(value, "%Y-%m-%d")
        except ValueError:
            return "That doesn't seem like a valid date. Please use **YYYY-MM-DD** format."
        if value < self.data.start_date:
            return "End date cannot be before the start date. Please enter a valid end date."
        self.data.end_date = value
        self.step = ReservationStep.COLLECT_END_TIME
        return (
            "**Step 8 of 10:** Please enter your **parking end time**.\n\n"
            "Format: **HH:MM** (24-hour, e.g., 18:00 or 20:00)"
        )

    def _handle_end_time(self, value: str) -> str:
        import re
        if not re.match(r"^\d{1,2}:\d{2}$", value):
            return "Please enter the time in **HH:MM** format (e.g., 18:00 or 20:00)."
        self.data.end_time = value
        self.step = ReservationStep.COLLECT_ZONE
        options = "\n".join([f"  **{k}** - {v}" for k, v in ZONES.items()])
        return (
            f"**Step 9 of 10:** Please select your **preferred parking zone** "
            f"(enter the letter A-E):\n\n{options}"
        )

    def _handle_zone(self, value: str) -> str:
        val_upper = value.upper()
        if val_upper in ZONES:
            self.data.zone = ZONES[val_upper]
        else:
            options = "\n".join([f"  **{k}** - {v}" for k, v in ZONES.items()])
            return f"Please enter a valid zone (A-E):\n\n{options}"
        self.step = ReservationStep.COLLECT_SLOT
        slots = PARKING_SLOTS_BY_ZONE.get(self.data.zone, [])
        slot_lines = "\n".join([f"  **{slot}**" for slot in slots])
        return (
            "**Step 10 of 10:** Please choose your **exact parking slot** in the selected zone:\n\n"
            f"{slot_lines}\n\n"
            "Type the slot code (for example: **A-02**)."
        )

    def _handle_slot(self, value: str) -> str:
        slot_code = value.strip().upper()
        allowed_slots = PARKING_SLOTS_BY_ZONE.get(self.data.zone, [])
        if slot_code not in allowed_slots:
            slot_lines = "\n".join([f"  **{slot}**" for slot in allowed_slots])
            return (
                "Please enter a valid slot code from the list below:\n\n"
                f"{slot_lines}"
            )
        self.data.parking_slot = slot_code
        self.step = ReservationStep.CONFIRM
        return (
            f"Almost done! Here's your reservation summary:\n\n"
            f"{self.data.summary()}\n\n"
            "Please type **'confirm'** to submit your reservation, "
            "or **'cancel'** to start over."
        )

    def _handle_confirmation(self, value: str) -> str:
        if value.lower() in ("confirm", "yes", "ok", "y"):
            self.data.submitted_at = datetime.now().isoformat()
            self.data.status = "pending_admin_approval"
            self.step = ReservationStep.SUBMITTED

            # Persist to file storage
            try:
                from .storage import save_reservation
                res_id = save_reservation(self.data.to_dict())
            except ValueError as conflict_error:
                self.step = ReservationStep.COLLECT_ZONE
                return (
                    "A reservation already exists for the same **zone, parking slot, and duration**.\n\n"
                    f"{conflict_error}\n\n"
                    "Please choose a different zone/slot or adjust your reservation time."
                )
            except Exception:
                res_id = "N/A"

            return (
                f"Your reservation has been **successfully submitted!**\n\n"
                f"{self.data.summary()}\n\n"
                f"**Reservation ID:** `{res_id}`\n\n"
                "**What happens next:**\n"
                "- An administrator will review and confirm your reservation.\n"
                "- You'll typically receive confirmation within **30 minutes**.\n"
                "- For urgent inquiries, call: **+1-800-SMARTPARK**\n\n"
                "Thank you for choosing SmartPark! Is there anything else I can help you with?"
            )
        elif value.lower() in ("cancel", "no", "n"):
            self.reset()
            return "Reservation cancelled. Feel free to start a new reservation anytime by typing **'reserve'**."
        else:
            return "Please type **'confirm'** to submit or **'cancel'** to start over."
