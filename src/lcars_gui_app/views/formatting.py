"""Qt-free helpers that turn raw telemetry numbers into LCARS display text."""

GIB = 1024**3
WARNING_PERCENT = 75.0
CRITICAL_PERCENT = 90.0


def format_used_total(used_bytes: int | None, total_bytes: int | None) -> str:
    """Format a used/total byte pair as GiB.

    Args:
        used_bytes: Bytes in use, or None if unknown.
        total_bytes: Total bytes, or None if unknown.

    Returns:
        Text like "12.3 / 931.5 GiB", or "--" when either value is missing.
    """
    if used_bytes is None or total_bytes is None:
        return "--"
    return f"{used_bytes / GIB:.1f} / {total_bytes / GIB:.1f} GiB"


def format_rate(bytes_per_sec: float | None) -> str:
    """Format a transfer rate with a readable unit.

    Args:
        bytes_per_sec: Rate in bytes per second, or None if unknown.

    Returns:
        Text like "512 KB/s" or "1.2 MB/s", or "--" when unknown.
    """
    if bytes_per_sec is None:
        return "--"
    if bytes_per_sec >= 1024**3:
        return f"{bytes_per_sec / 1024**3:.1f} GB/s"
    if bytes_per_sec >= 1024**2:
        return f"{bytes_per_sec / 1024**2:.1f} MB/s"
    return f"{bytes_per_sec / 1024:.0f} KB/s"


def format_uptime(seconds: float | None) -> str:
    """Format an uptime in days, hours and minutes.

    Args:
        seconds: Seconds since boot, or None if unknown.

    Returns:
        Text like "3D 04H 12M", or "--" when unknown.
    """
    if seconds is None:
        return "--"
    minutes_total = int(seconds) // 60
    days, minutes_left = divmod(minutes_total, 24 * 60)
    hours, minutes = divmod(minutes_left, 60)
    return f"{days}D {hours:02d}H {minutes:02d}M"


def usage_level(percent: float | None) -> str:
    """Classify a usage percentage for coloring a meter.

    Args:
        percent: Usage from 0 to 100, or None if unknown.

    Returns:
        "critical", "warning" or "normal".
    """
    if percent is None:
        return "normal"
    if percent >= CRITICAL_PERCENT:
        return "critical"
    if percent >= WARNING_PERCENT:
        return "warning"
    return "normal"
