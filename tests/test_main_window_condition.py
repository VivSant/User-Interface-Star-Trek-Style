"""Tests for the ship condition rules."""

from lcars_gui_app.viewmodels.telemetry_vm import compute_condition


def test_normal_readings_are_green() -> None:
    """Typical temperature and memory use give GREEN."""
    assert compute_condition(63.0, 36.0) == "GREEN"


def test_missing_readings_stay_green() -> None:
    """A machine without sensors never raises a false alarm."""
    assert compute_condition(None, None) == "GREEN"


def test_warm_or_busy_is_yellow() -> None:
    """Either reading crossing its yellow limit gives YELLOW."""
    assert compute_condition(80.0, 36.0) == "YELLOW"
    assert compute_condition(63.0, 91.0) == "YELLOW"


def test_hot_or_full_is_red() -> None:
    """Either reading crossing its red limit gives RED."""
    assert compute_condition(95.0, 10.0) == "RED"
    assert compute_condition(None, 98.0) == "RED"
