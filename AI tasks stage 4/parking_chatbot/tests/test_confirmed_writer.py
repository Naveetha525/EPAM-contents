"""Tests for Stage 3 confirmed reservation text-file recording."""

from pathlib import Path

import src.confirmed_writer as writer


def _configure_temp_files(monkeypatch, tmp_path: Path):
    data_dir = tmp_path / "reservations"
    monkeypatch.setattr(writer, "STORAGE_DIR", data_dir)
    monkeypatch.setattr(writer, "CONFIRMED_FILE", data_dir / "confirmed_reservations.txt")
    monkeypatch.setattr(writer, "CONFIRMED_INDEX_FILE", data_dir / "confirmed_reservations_index.json")


def _sample_reservation(**overrides):
    base = {
        "id": "RES-1001",
        "name": "John",
        "surname": "Doe",
        "car_number": "TN09AB1234",
        "start_date": "2026-06-03",
        "start_time": "09:00",
        "end_date": "2026-06-03",
        "end_time": "18:00",
    }
    base.update(overrides)
    return base


def test_build_confirmed_entry_uses_required_format():
    entry = writer.build_confirmed_entry(
        _sample_reservation(),
        approval_time="2026-06-03T10:30:00",
    )
    assert entry == (
        "John Doe | TN09AB1234 | 2026-06-03 09:00 to 2026-06-03 18:00 | 2026-06-03T10:30:00"
    )


def test_append_confirmed_reservation_writes_once_per_reservation(monkeypatch, tmp_path):
    _configure_temp_files(monkeypatch, tmp_path)

    first = writer.append_confirmed_reservation(
        _sample_reservation(),
        approval_time="2026-06-03T10:30:00",
    )
    second = writer.append_confirmed_reservation(
        _sample_reservation(),
        approval_time="2026-06-03T10:31:00",
    )

    lines = writer.CONFIRMED_FILE.read_text(encoding="utf-8").strip().splitlines()
    assert first["written"] is True
    assert second["written"] is False
    assert len(lines) == 1


def test_sanitizes_newlines_and_pipes(monkeypatch, tmp_path):
    _configure_temp_files(monkeypatch, tmp_path)

    writer.append_confirmed_reservation(
        _sample_reservation(name="John|Admin\nInjected", car_number="TN09|AB\n1234"),
        approval_time="2026-06-03T10:30:00",
    )

    line = writer.CONFIRMED_FILE.read_text(encoding="utf-8").strip()
    assert "\n" not in line
    assert "John Admin Injected" in line
    assert "TN09 AB 1234" in line