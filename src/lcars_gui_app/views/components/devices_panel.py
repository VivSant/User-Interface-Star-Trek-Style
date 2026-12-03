"""Devices page: storage, processor, memory and power readouts."""

from collections.abc import Iterable

from PySide6.QtWidgets import (
    QButtonGroup,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from lcars_gui_app.models.telemetry import StorageMountTelemetry, TelemetrySnapshot
from lcars_gui_app.views.formatting import (
    format_rate,
    format_uptime,
    format_used_total,
    usage_level,
)
from lcars_gui_app.views.layout_tokens import LCARS_AMBER, LCARS_GOLD, LCARS_LAVENDER

LEVEL_COLORS = {
    "normal": LCARS_AMBER,
    "warning": LCARS_GOLD,
    "critical": "#CC2222",
}
CORES_PER_ROW = 4
SECTION_BUTTON_QSS = f"""
    QPushButton {{
        background: {LCARS_LAVENDER};
        color: #000000;
        font-size: 14px;
        font-weight: bold;
        border: none;
        border-radius: 14px;
        padding: 6px 18px;
    }}
    QPushButton:hover:!checked {{
        background: {LCARS_GOLD};
    }}
    QPushButton:checked {{
        background: {LCARS_AMBER};
    }}
"""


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


class _Meter(QWidget):
    """One LCARS readout row: name, usage bar and value text."""

    def __init__(self, name: str, parent: QWidget | None = None) -> None:
        """Build the row.

        Args:
            name: Text shown on the left, e.g. "/home" or "CORE 3".
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self._level: str | None = None

        self._name = QLabel(name)
        self._name.setMinimumWidth(90)
        self._name.setStyleSheet(
            f"color: {LCARS_LAVENDER}; font-size: 14px; font-weight: bold;"
        )

        self._bar = QProgressBar()
        self._bar.setRange(0, 1000)
        self._bar.setTextVisible(False)
        self._bar.setFixedHeight(14)

        self._value = QLabel("--")
        self._value.setStyleSheet(f"color: {LCARS_AMBER}; font-size: 14px;")

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 2, 0, 2)
        row.setSpacing(10)
        row.addWidget(self._name)
        row.addWidget(self._bar, stretch=1)
        row.addWidget(self._value)
        self._apply_level("normal")

    def set_reading(
        self, percent: float | None, text: str, invert_level: bool = False
    ) -> None:
        """Show a new reading.

        Args:
            percent: Fill from 0 to 100, or None if unknown.
            text: Value text shown on the right.
            invert_level: Color by how empty the bar is instead of how full,
                for readings where low is bad (battery).
        """
        self._bar.setValue(round((percent or 0.0) * 10))
        self._value.setText(text)
        if invert_level and percent is not None:
            self._apply_level(usage_level(100.0 - percent))
        else:
            self._apply_level(usage_level(percent))

    def _apply_level(self, level: str) -> None:
        """Recolor the bar, only when its level actually changes.

        Args:
            level: "normal", "warning" or "critical".
        """
        if level == self._level:
            return
        self._level = level
        self._bar.setStyleSheet(
            "QProgressBar { background: #222222; border: none;"
            " border-radius: 7px; }"
            f"QProgressBar::chunk {{ background: {LEVEL_COLORS[level]};"
            " border-radius: 7px; }"
        )


class DevicesPanel(QWidget):
    """Live view of the machine's drives, processor, memory and power."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Build the four empty sections; readings arrive via update_snapshot.

        Args:
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self._mount_meters: dict[str, _Meter] = {}
        self._core_meters: list[_Meter] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        # Section buttons on top, one page per section below them
        self._nav_row = QHBoxLayout()
        self._nav_row.setSpacing(8)
        self._section_buttons = QButtonGroup(self)
        self._section_buttons.setExclusive(True)
        self._pages = QStackedWidget()
        layout.addLayout(self._nav_row)
        layout.addWidget(self._pages, stretch=1)

        # Storage
        storage = self._add_section("STORAGE")
        self._storage_io = self._info_label("READ -- · WRITE --")
        storage.addWidget(self._storage_io)
        self._storage_box = QVBoxLayout()
        storage.addLayout(self._storage_box)

        # Processor
        processor = self._add_section("PROCESSOR")
        self._cpu_info = self._info_label("-- MHz · LOAD -- / -- / --")
        processor.addWidget(self._cpu_info)
        self._core_grid = QGridLayout()
        self._core_grid.setHorizontalSpacing(24)
        processor.addLayout(self._core_grid)

        # Memory
        memory = self._add_section("MEMORY")
        self._ram_meter = _Meter("RAM")
        self._swap_meter = _Meter("SWAP")
        memory.addWidget(self._ram_meter)
        memory.addWidget(self._swap_meter)

        # Power
        power = self._add_section("POWER")
        self._battery_meter = _Meter("BATTERY")
        self._battery_meter.hide()  # shown only on machines with a battery
        power.addWidget(self._battery_meter)
        self._power_info = self._info_label("POWER SOURCE: -- · UPTIME --")
        power.addWidget(self._power_info)

        # Push each page's content to the top, and the buttons to the left
        for page_layout in (storage, processor, memory, power):
            page_layout.addStretch()
        self._nav_row.addStretch()

        self._section_buttons.idClicked.connect(self._pages.setCurrentIndex)
        self._section_buttons.button(0).setChecked(True)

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
                meter = _Meter(mountpoint)
                self._storage_box.addWidget(meter)
                self._mount_meters[mountpoint] = meter

        for drive in drives:
            self._mount_meters[drive.mountpoint].set_reading(
                drive.percent, format_used_total(drive.used_bytes, drive.total_bytes)
            )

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
                meter = _Meter(f"CORE {index}")
                row, column = divmod(index, CORES_PER_ROW)
                self._core_grid.addWidget(meter, row, column)
                self._core_meters.append(meter)

        for meter, percent in zip(self._core_meters, cpu.per_core_percent):
            meter.set_reading(percent, f"{percent:.0f}%")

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

    def _add_section(self, title: str) -> QVBoxLayout:
        """Add a section button and its page.

        Args:
            title: Button text, e.g. "STORAGE".

        Returns:
            The page's layout, for the caller to fill.
        """
        index = self._pages.count()
        button = QPushButton(title)
        button.setCheckable(True)
        button.setStyleSheet(SECTION_BUTTON_QSS)
        self._section_buttons.addButton(button, index)
        self._nav_row.addWidget(button)

        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(6)
        self._pages.addWidget(page)
        return page_layout

    @staticmethod
    def _info_label(text: str) -> QLabel:
        """Create a small gold info line under a section heading.

        Args:
            text: Initial text.

        Returns:
            The styled label.
        """
        label = QLabel(text)
        label.setStyleSheet(f"color: {LCARS_GOLD}; font-size: 14px;")
        return label


# This was built by referencing the following Qt documentation:
# QProgressBar, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QProgressBar.html
# Qt Style Sheets examples (customizing QProgressBar), find it here:
# https://doc.qt.io/qt-6/stylesheet-examples.html
