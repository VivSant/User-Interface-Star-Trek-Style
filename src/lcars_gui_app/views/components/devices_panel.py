"""Devices page: storage, processor, memory and power readouts."""

from collections.abc import Iterable

from PySide6.QtWidgets import QGridLayout, QVBoxLayout, QWidget

from lcars_gui_app.models.telemetry import StorageMountTelemetry, TelemetrySnapshot
from lcars_gui_app.views.components.lcars_sections import (
    LcarsMeter,
    SectionedPanel,
    align_meters,
)
from lcars_gui_app.views.formatting import (
    format_rate,
    format_uptime,
    format_used_total,
)

CORES_PER_ROW = 4


def physical_drives(
    mounts: Iterable[StorageMountTelemetry],
) -> list[StorageMountTelemetry]:
    """Keep one entry per real drive partition.

    Drops virtual mounts (sandbox bind mounts, loop devices, anything without a
    size) and repeats of the same partition, such as btrfs subvolumes mounted
    at both / and /home.

    Args:
        mounts: Mounts reported by the telemetry collector.

    Returns:
        Real partitions, one per device, sorted by mount point.
    """
    seen_devices: set[str] = set()
    seen_mountpoints: set[str] = set()
    drives: list[StorageMountTelemetry] = []
    # Shortest mount point first, so "/" wins over "/home" for the same device
    for mount in sorted(mounts, key=lambda m: len(m.mountpoint)):
        if not mount.device.startswith("/dev/") or mount.device.startswith("/dev/loop"):
            continue
        if not mount.total_bytes:
            continue
        if mount.device in seen_devices or mount.mountpoint in seen_mountpoints:
            continue
        seen_devices.add(mount.device)
        seen_mountpoints.add(mount.mountpoint)
        drives.append(mount)
    return sorted(drives, key=lambda m: m.mountpoint)


class DevicesPanel(SectionedPanel):
    """Live view of the machine's drives, processor, memory and power."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Build the four empty sections; readings arrive via update_snapshot.

        Args:
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self._mount_meters: dict[str, LcarsMeter] = {}
        self._core_meters: list[LcarsMeter] = []

        # Storage
        storage = self.add_section("STORAGE")
        self._storage_io = self.info_label("READ -- · WRITE --")
        storage.addWidget(self._storage_io)
        self._storage_box = QVBoxLayout()
        storage.addLayout(self._storage_box)

        # Processor
        processor = self.add_section("PROCESSOR")
        self._cpu_info = self.info_label("-- MHz · LOAD -- / -- / --")
        processor.addWidget(self._cpu_info)
        self._core_grid = QGridLayout()
        self._core_grid.setHorizontalSpacing(24)
        processor.addLayout(self._core_grid)

        # Memory
        memory = self.add_section("MEMORY")
        self._ram_meter = LcarsMeter("RAM")
        self._swap_meter = LcarsMeter("SWAP")
        memory.addWidget(self._ram_meter)
        memory.addWidget(self._swap_meter)

        # Power
        power = self.add_section("POWER")
        self._battery_meter = LcarsMeter("BATTERY")
        self._battery_meter.hide()  # shown only on machines with a battery
        power.addWidget(self._battery_meter)
        self._power_info = self.info_label("POWER SOURCE: -- · UPTIME --")
        power.addWidget(self._power_info)

        self.finish_sections()

    def update_snapshot(self, snapshot: TelemetrySnapshot) -> None:
        """Refresh every section from a telemetry snapshot.

        Args:
            snapshot: Latest reading from the telemetry collector.
        """
        self._update_storage(snapshot)
        self._update_processor(snapshot)
        self._update_memory(snapshot)
        self._update_power(snapshot)

    def _update_storage(self, snapshot: TelemetrySnapshot) -> None:
        """Show one meter per mounted drive, plus disk read/write speed."""
        storage = snapshot.storage
        self._storage_io.setText(
            f"READ {format_rate(storage.read_bytes_per_sec)}"
            f" · WRITE {format_rate(storage.write_bytes_per_sec)}"
        )

        drives = physical_drives(storage.mounts)
        mountpoints = [drive.mountpoint for drive in drives]
        if mountpoints != list(self._mount_meters):
            # Drives were added or removed: rebuild the rows
            for meter in self._mount_meters.values():
                meter.deleteLater()
            self._mount_meters = {}
            for mountpoint in mountpoints:
                meter = LcarsMeter(mountpoint)
                self._storage_box.addWidget(meter)
                self._mount_meters[mountpoint] = meter

        for drive in drives:
            self._mount_meters[drive.mountpoint].set_reading(
                drive.percent, format_used_total(drive.used_bytes, drive.total_bytes)
            )
        align_meters(self._mount_meters.values())

    def _update_processor(self, snapshot: TelemetrySnapshot) -> None:
        """Show clock speed, load averages and one meter per core."""
        cpu = snapshot.cpu
        freq = f"{cpu.freq_mhz:.0f} MHz" if cpu.freq_mhz is not None else "-- MHz"
        loads = " / ".join(
            f"{value:.2f}" if value is not None else "--"
            for value in (cpu.load_avg_1m, cpu.load_avg_5m, cpu.load_avg_15m)
        )
        self._cpu_info.setText(f"{freq} · LOAD {loads}")

        if len(cpu.per_core_percent) != len(self._core_meters):
            for meter in self._core_meters:
                meter.deleteLater()
            self._core_meters = []
            for index in range(len(cpu.per_core_percent)):
                meter = LcarsMeter(f"CORE {index}")
                row, column = divmod(index, CORES_PER_ROW)
                self._core_grid.addWidget(meter, row, column)
                self._core_meters.append(meter)

        for meter, percent in zip(self._core_meters, cpu.per_core_percent):
            meter.set_reading(percent, f"{percent:.0f}%")
        align_meters(self._core_meters)

    def _update_memory(self, snapshot: TelemetrySnapshot) -> None:
        """Show RAM and swap use."""
        memory = snapshot.memory
        self._ram_meter.set_reading(
            memory.virtual_percent,
            format_used_total(memory.virtual_used_bytes, memory.virtual_total_bytes),
        )
        if memory.swap_total_bytes:
            self._swap_meter.set_reading(
                memory.swap_percent,
                format_used_total(memory.swap_used_bytes, memory.swap_total_bytes),
            )
        else:
            self._swap_meter.set_reading(None, "NO SWAP")
        align_meters((self._ram_meter, self._swap_meter))

    def _update_power(self, snapshot: TelemetrySnapshot) -> None:
        """Show battery level (if any), power source and uptime."""
        sensors = snapshot.sensors
        if sensors.battery_percent is None:
            self._battery_meter.hide()
            source = "AC (NO BATTERY)"
        else:
            self._battery_meter.show()
            # A low battery is the critical case, so color it inverted
            self._battery_meter.set_reading(
                sensors.battery_percent,
                f"{sensors.battery_percent:.0f}%",
                invert_level=True,
            )
            source = "AC" if sensors.power_plugged else "BATTERY"
        self._power_info.setText(
            f"POWER SOURCE: {source} · UPTIME {format_uptime(sensors.uptime_seconds)}"
        )


# This was built by referencing the following Qt documentation:
# QProgressBar, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QProgressBar.html
# Qt Style Sheets examples (customizing QProgressBar), find it here:
# https://doc.qt.io/qt-6/stylesheet-examples.html
