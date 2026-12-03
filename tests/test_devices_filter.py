"""Tests for filtering mounts down to real drives."""

import psutil

from lcars_gui_app.models.telemetry import StorageMountTelemetry as Mount
from lcars_gui_app.views.components.devices_panel import physical_drives

GIB = 1024**3


def test_keeps_one_row_per_real_partition() -> None:
    """Each kind of mount Linux commonly reports is handled correctly.

    The names below are made-up examples of each case, not one specific PC.
    """
    mounts = [
        Mount("/sandbox/bind", "/dev/sdx1"),
        # Same partition mounted twice (btrfs subvolumes) -> kept once, as "/"
        Mount("/home", "/dev/sdx2", 900 * GIB, 300 * GIB, 33.0),
        Mount("/", "/dev/sdx2", 900 * GIB, 300 * GIB, 33.0),
        Mount("/boot", "/dev/sdx3", 2 * GIB, 1 * GIB, 50.0),
        # Loop device (snap package image) -> dropped
        Mount("/snap/example", "/dev/loop0", 1 * GIB, 1 * GIB, 100.0),
        # Virtual filesystem, not a /dev device -> dropped
        Mount("/proc", "proc", 0, 0, None),
    ]
    assert [d.mountpoint for d in physical_drives(mounts)] == ["/", "/boot"]


def _this_machines_mounts() -> list[Mount]:
    """Read the real mounts of whatever computer runs the tests."""
    mounts = []
    for part in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except OSError:  # includes PermissionError
            usage = None
        mounts.append(
            Mount(
                part.mountpoint,
                part.device,
                usage.total if usage else None,
                usage.used if usage else None,
                usage.percent if usage else None,
            )
        )
    return mounts


def test_this_machines_drives_follow_the_rules() -> None:
    """On any PC, the filtered list only holds real, distinct, sized drives."""
    drives = physical_drives(_this_machines_mounts())

    devices = [d.device for d in drives]
    mountpoints = [d.mountpoint for d in drives]
    assert len(devices) == len(set(devices)), "a partition is listed twice"
    assert len(mountpoints) == len(set(mountpoints)), "a mount point repeats"
    assert mountpoints == sorted(mountpoints)
    for drive in drives:
        assert drive.device.startswith("/dev/")
        assert not drive.device.startswith("/dev/loop")
        assert drive.total_bytes
