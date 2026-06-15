"""Tests for pricing module calculations."""

from src.pricing import (
    calculate_duration_hours,
    calculate_reservation_price,
    format_price_display,
    get_hourly_rate,
)


def test_calculate_duration_hours_minimum_window():
    hours = calculate_duration_hours("2026-06-10", "10:00", "2026-06-10", "10:10")
    assert hours == 0.5


def test_get_hourly_rate_unknown_defaults_to_standard():
    rate = get_hourly_rate("Unknown Zone", "Unknown Vehicle")
    assert rate == 210


def test_calculate_reservation_price_daily_plus_remaining_hours():
    total, breakdown = calculate_reservation_price(
        zone="Zone A - Ground Floor (Standard)",
        vehicle_type="Standard Vehicle",
        start_date="2026-06-10",
        start_time="08:00",
        end_date="2026-06-11",
        end_time="10:00",
    )
    # 1 full day (1250) + 2 hours at 210 = 1670
    assert total == 1670
    assert "Total Price" in breakdown


def test_format_price_display_inr_formatting():
    assert format_price_display(12345) == "₹12,345"
