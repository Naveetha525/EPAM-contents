"""
Pricing utility module - calculates reservation costs based on zone, vehicle type, and duration.

Data Classification:
- STATIC DATA (stored in vector database): Pricing structure, rates, facility info, booking process
- DYNAMIC DATA (stored in SQL database): Space availability, working hours updates, real-time changes
"""

from datetime import datetime
from typing import Dict, Tuple

# STATIC DATA - Pricing rates (stored in vector database)
PRICING_RATES = {
    "Zone A - Ground Floor (Standard)": {
        "Standard Vehicle": 210,
        "SUV / Large Vehicle": 250,
        "Motorcycle / Two-Wheeler": 80,
        "Electric Vehicle (EV)": 290,
    },
    "Zone B - First Floor (Standard)": {
        "Standard Vehicle": 210,
        "SUV / Large Vehicle": 250,
        "Motorcycle / Two-Wheeler": 80,
        "Electric Vehicle (EV)": 290,
    },
    "Zone C - Second Floor (Compact)": {
        "Standard Vehicle": 210,
        "SUV / Large Vehicle": 250,
        "Motorcycle / Two-Wheeler": 80,
        "Electric Vehicle (EV)": 290,
    },
    "Zone D - Basement Level 1 (Premium Covered)": {
        "Standard Vehicle": 330,
        "SUV / Large Vehicle": 330,
        "Motorcycle / Two-Wheeler": 330,
        "Electric Vehicle (EV)": 330,
    },
    "Zone E - Basement Level 2 (SUV/Large)": {
        "Standard Vehicle": 250,
        "SUV / Large Vehicle": 250,
        "Motorcycle / Two-Wheeler": 250,
        "Electric Vehicle (EV)": 250,
    },
}

DAILY_RATES = {
    "Standard Vehicle": 1250,
    "SUV / Large Vehicle": 1660,
    "Motorcycle / Two-Wheeler": 660,
    "Electric Vehicle (EV)": 1580,
}

DISCOUNTS = {
    "senior_citizen": 0.20,  # 20% off for 65+
    "disabled": 0.30,  # 30% off for persons with disabilities
    "early_bird": 0.15,  # 15% off before 8 AM on weekdays
    "night_owl": 0.10,  # 10% off after 8 PM on weekdays
}


def calculate_duration_hours(
    start_date: str,
    start_time: str,
    end_date: str,
    end_time: str,
) -> float:
    """
    Calculate duration in hours between start and end times.
    
    Args:
        start_date: Start date (YYYY-MM-DD format)
        start_time: Start time (HH:MM format)
        end_date: End date (YYYY-MM-DD format)
        end_time: End time (HH:MM format)
    
    Returns:
        Duration in hours (float)
    """
    try:
        start_dt = datetime.strptime(f"{start_date} {start_time}", "%Y-%m-%d %H:%M")
        end_dt = datetime.strptime(f"{end_date} {end_time}", "%Y-%m-%d %H:%M")
        duration = (end_dt - start_dt).total_seconds() / 3600
        return max(0.5, duration)  # Minimum 0.5 hours
    except ValueError:
        return 1.0


def get_hourly_rate(zone: str, vehicle_type: str) -> float:
    """
    Get hourly rate for a given zone and vehicle type.
    
    Args:
        zone: Zone name (e.g., "Zone A - Ground Floor (Standard)")
        vehicle_type: Vehicle type (e.g., "Standard Vehicle")
    
    Returns:
        Hourly rate in INR
    """
    return PRICING_RATES.get(zone, {}).get(vehicle_type, 210)


def calculate_reservation_price(
    zone: str,
    vehicle_type: str,
    start_date: str,
    start_time: str,
    end_date: str,
    end_time: str,
) -> Tuple[float, str]:
    """
    Calculate total reservation price with pricing breakdown.
    
    Args:
        zone: Parking zone
        vehicle_type: Type of vehicle
        start_date: Start date (YYYY-MM-DD)
        start_time: Start time (HH:MM)
        end_date: End date (YYYY-MM-DD)
        end_time: End time (HH:MM)
    
    Returns:
        Tuple of (total_price: float, breakdown: str)
    """
    duration_hours = calculate_duration_hours(start_date, start_time, end_date, end_time)
    hourly_rate = get_hourly_rate(zone, vehicle_type)
    
    # Calculate base price
    if duration_hours >= 24:
        # Use daily rate for full days
        full_days = int(duration_hours // 24)
        remaining_hours = duration_hours % 24
        daily_rate = DAILY_RATES.get(vehicle_type, 1250)
        price = (full_days * daily_rate) + (remaining_hours * hourly_rate)
    else:
        price = duration_hours * hourly_rate
    
    # Round to nearest rupee
    total_price = round(price)
    
    # Create breakdown
    breakdown = (
        f"**Duration:** {duration_hours:.2f} hours\n"
        f"**Hourly Rate:** ₹{hourly_rate}/hour\n"
        f"**Zone:** {zone}\n"
        f"**Vehicle Type:** {vehicle_type}\n"
        f"**Total Price:** ₹{total_price}"
    )
    
    return total_price, breakdown


def format_price_display(price: float) -> str:
    """Format price for display."""
    return f"₹{int(price):,}"


def get_pricing_overview_markdown() -> str:
    """Return a fixed INR pricing overview for chatbot answers."""
    return (
        "At SmartPark, our parking rates are in **INR (₹)**:\n\n"
        "- **Standard Vehicle (Zone A, B, C):** ₹210 per hour\n"
        "- **Premium Covered (Zone D):** ₹330 per hour\n"
        "- **SUV / Large Vehicle (Zone E):** ₹250 per hour\n"
        "- **Electric Vehicle (EV):** ₹290 per hour\n"
        "- **Motorcycle / Two-Wheeler:** ₹80 per hour\n\n"
        "**Daily Rates (up to 24 hours):**\n"
        "- Standard Vehicle: ₹1,250\n"
        "- Premium Covered: ₹2,080\n"
        "- SUV / Large Vehicle: ₹1,660\n"
        "- Motorcycle / Two-Wheeler: ₹660\n\n"
        "Share your zone, vehicle type, and duration, and I can calculate the exact total in INR for your booking."
    )
