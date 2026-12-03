"""Network information for the Network Options page (no Qt, safe to test).

Interface details come from psutil. Wi-Fi status and the Wi-Fi on/off switch
use NetworkManager's command-line tool, nmcli, when it is installed.
"""

from __future__ import annotations

import re
import shutil
import socket
import subprocess
import time
from dataclasses import dataclass

import psutil  # type: ignore[reportMissingModuleSource]

LATENCY_HOST = ("1.1.1.1", 53)
NMCLI_TIMEOUT_S = 5.0
# nmcli's terse (-t) output separates fields with ":" and escapes real
# colons inside a value as "\:"
_TERSE_FIELD_SPLIT = re.compile(r"(?<!\\):")


@dataclass(frozen=True)
class InterfaceInfo:
    """One network adapter as shown on the Network Options page."""

    name: str
    is_up: bool
    speed_mbps: int | None = None
    ipv4: str | None = None
    mac: str | None = None


@dataclass(frozen=True)
class WifiStatus:
    """Wi-Fi state reported by nmcli."""

    available: bool
    enabled: bool | None = None
    ssid: str | None = None
    signal_percent: int | None = None


def build_interfaces(stats: dict, addrs: dict) -> list[InterfaceInfo]:
    """Combine psutil interface stats and addresses into display records.

    Args:
        stats: Result of psutil.net_if_stats().
        addrs: Result of psutil.net_if_addrs().

    Returns:
        One record per adapter except loopback, sorted by name.
    """
    interfaces: list[InterfaceInfo] = []
    for name in sorted(stats):
        if name == "lo":
            continue
        stat = stats[name]
        ipv4 = mac = None
        for addr in addrs.get(name, ()):
            if addr.family == socket.AF_INET and ipv4 is None:
                ipv4 = addr.address
            elif addr.family == psutil.AF_LINK and mac is None:
                mac = addr.address
        interfaces.append(
            InterfaceInfo(
                name=name,
                is_up=bool(stat.isup),
                speed_mbps=stat.speed or None,  # 0 means unknown
                ipv4=ipv4,
                mac=mac,
            )
        )
    return interfaces


def read_interfaces() -> list[InterfaceInfo]:
    """Return the machine's network adapters.

    Returns:
        Adapter records, or an empty list if psutil cannot read them.
    """
    try:
        return build_interfaces(psutil.net_if_stats(), psutil.net_if_addrs())
    except OSError:
        return []


def measure_latency_ms(
    host: tuple[str, int] = LATENCY_HOST, timeout_s: float = 2.0
) -> float | None:
    """Time a TCP connection to check that the internet is reachable.

    This blocks for up to timeout_s, so call it from a background thread.

    Args:
        host: (address, port) to connect to.
        timeout_s: Seconds to wait before giving up.

    Returns:
        Connection time in milliseconds, or None if unreachable.
    """
    start = time.perf_counter()
    try:
        with socket.create_connection(host, timeout=timeout_s):
            pass
    except OSError:
        return None
    return (time.perf_counter() - start) * 1000.0


def split_terse(line: str) -> list[str]:
    r"""Split one line of nmcli terse output into its fields.

    Args:
        line: A line such as "yes:My\:Network:72".

    Returns:
        Unescaped field values, e.g. ["yes", "My:Network", "72"].
    """
    return [field.replace("\\:", ":") for field in _TERSE_FIELD_SPLIT.split(line)]


def parse_active_wifi(output: str) -> tuple[str, int | None] | None:
    """Find the connected network in `nmcli -t -f ACTIVE,SSID,SIGNAL dev wifi`.

    Args:
        output: The command's standard output.

    Returns:
        (ssid, signal percent) of the active network, or None if not connected.
    """
    for line in output.splitlines():
        fields = split_terse(line)
        if len(fields) >= 3 and fields[0] == "yes":
            signal = int(fields[2]) if fields[2].isdigit() else None
            return fields[1], signal
    return None


def _run_nmcli(*args: str) -> str | None:
    """Run nmcli and return its output, or None if it failed.

    Args:
        *args: Arguments after "nmcli".

    Returns:
        Standard output text, or None on any error.
    """
    try:
        result = subprocess.run(
            ["nmcli", *args],
            capture_output=True,
            text=True,
            timeout=NMCLI_TIMEOUT_S,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout if result.returncode == 0 else None


def read_wifi_status() -> WifiStatus:
    """Read whether Wi-Fi is on and which network is connected.

    This runs nmcli, so call it from a background thread.

    Returns:
        The Wi-Fi status; available is False when nmcli is not installed.
    """
    if shutil.which("nmcli") is None:
        return WifiStatus(available=False)

    radio = _run_nmcli("radio", "wifi")
    enabled = None if radio is None else radio.strip() == "enabled"
    active = None
    if enabled:
        listing = _run_nmcli(
            "-t", "-f", "ACTIVE,SSID,SIGNAL", "dev", "wifi", "list", "--rescan", "no"
        )
        active = parse_active_wifi(listing or "")
    return WifiStatus(
        available=True,
        enabled=enabled,
        ssid=active[0] if active else None,
        signal_percent=active[1] if active else None,
    )


def set_wifi_enabled(enabled: bool) -> bool:
    """Turn the Wi-Fi radio on or off with nmcli.

    Args:
        enabled: True to turn Wi-Fi on, False to turn it off.

    Returns:
        True if nmcli accepted the change.
    """
    return _run_nmcli("radio", "wifi", "on" if enabled else "off") is not None


# This was built by referencing the following documentation:
# psutil net_if_addrs / net_if_stats, find it here:
# https://psutil.readthedocs.io/en/latest/#network
# nmcli (NetworkManager command-line client), find it here:
# https://networkmanager.dev/docs/api/latest/nmcli.html
