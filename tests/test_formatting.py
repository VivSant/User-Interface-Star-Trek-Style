"""Tests for the telemetry display formatting helpers."""

from lcars_gui_app.views.formatting import (
    GIB,
    format_rate,
    format_uptime,
    format_used_total,
    usage_level,
)


def test_used_total_in_gib() -> None:
    """Byte counts are shown as GiB with one decimal."""
    assert format_used_total(12 * GIB, 64 * GIB) == "12.0 / 64.0 GiB"
    assert format_used_total(None, 64 * GIB) == "--"


def test_rate_picks_a_readable_unit() -> None:
    """Rates switch between KB/s, MB/s and GB/s."""
    assert format_rate(512 * 1024) == "512 KB/s"
    assert format_rate(1.5 * 1024**2) == "1.5 MB/s"
    assert format_rate(2 * 1024**3) == "2.0 GB/s"
    assert format_rate(None) == "--"


def test_uptime_in_days_hours_minutes() -> None:
    """Uptime is split into days, hours and minutes."""
    assert format_uptime(3 * 86400 + 4 * 3600 + 12 * 60 + 59) == "3D 04H 12M"
    assert format_uptime(59) == "0D 00H 00M"
    assert format_uptime(None) == "--"


def test_usage_level_thresholds() -> None:
    """Meters turn warning at 75% and critical at 90%."""
    assert usage_level(10.0) == "normal"
    assert usage_level(75.0) == "warning"
    assert usage_level(95.0) == "critical"
    assert usage_level(None) == "normal"
