"""Tests for filtering mounts down to real drives."""

from lcars_gui_app.models.telemetry import StorageMountTelemetry as Mount
from lcars_gui_app.views.components.devices_panel import physical_drives

GIB = 1024**3


def test_keeps_one_row_per_real_partition() -> None:
    """Sandbox mounts, loop devices and repeats are dropped."""
    mounts = [
        Mount("/usr/lib/x86_64-linux-gnu/GL/default", "/dev/nvme0n1p3"),
        Mount("/usr/lib/x86_64-linux-gnu/GL/default", "/dev/nvme0n1p3"),
        Mount("/home", "/dev/nvme0n1p3", 900 * GIB, 300 * GIB, 33.0),
        Mount("/", "/dev/nvme0n1p3", 900 * GIB, 300 * GIB, 33.0),
        Mount("/boot", "/dev/nvme0n1p2", 2 * GIB, 1 * GIB, 50.0),
        Mount("/snap/core", "/dev/loop3", 1 * GIB, 1 * GIB, 100.0),
        Mount("/proc", "proc", 0, 0, None),
    ]
    assert [d.mountpoint for d in physical_drives(mounts)] == ["/", "/boot"]
