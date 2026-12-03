"""Tests for the Qt-free network helpers."""

import socket
from types import SimpleNamespace

import psutil

from lcars_gui_app.models.network import (
    build_interfaces,
    parse_active_wifi,
    split_terse,
)


def _addr(family: int, address: str) -> SimpleNamespace:
    return SimpleNamespace(family=family, address=address)


def test_build_interfaces_skips_loopback_and_reads_addresses() -> None:
    """Each adapter gets its IPv4 and MAC; loopback is left out."""
    stats = {
        "lo": SimpleNamespace(isup=True, speed=0),
        "wlp3s0": SimpleNamespace(isup=True, speed=0),
        "enp4s0": SimpleNamespace(isup=False, speed=1000),
    }
    addrs = {
        "wlp3s0": [
            _addr(psutil.AF_LINK, "aa:bb:cc:dd:ee:ff"),
            _addr(socket.AF_INET, "192.168.1.20"),
        ],
    }
    result = build_interfaces(stats, addrs)

    assert [i.name for i in result] == ["enp4s0", "wlp3s0"]
    wifi = result[1]
    assert wifi.is_up and wifi.ipv4 == "192.168.1.20"
    assert wifi.mac == "aa:bb:cc:dd:ee:ff"
    assert wifi.speed_mbps is None  # 0 from psutil means "unknown"
    assert result[0].speed_mbps == 1000 and result[0].ipv4 is None


def test_split_terse_unescapes_colons() -> None:
    r"""Colons inside a value are escaped as \: by nmcli."""
    assert split_terse(r"yes:Cafe\:Guest:72") == ["yes", "Cafe:Guest", "72"]


def test_parse_active_wifi_finds_connected_network() -> None:
    """Only the line marked ACTIVE=yes is used."""
    output = "no:Neighbor:40\nyes:Enterprise-D:81\nno::12\n"
    assert parse_active_wifi(output) == ("Enterprise-D", 81)
    assert parse_active_wifi("no:Neighbor:40\n") is None
