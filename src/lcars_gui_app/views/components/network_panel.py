"""Network Options page: interfaces, live traffic, connection check and Wi-Fi."""

import threading
import time

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QGridLayout, QLabel, QPushButton, QWidget

from lcars_gui_app.models.network import (
    InterfaceInfo,
    WifiStatus,
    measure_latency_ms,
    read_interfaces,
    read_wifi_status,
    set_wifi_enabled,
)
from lcars_gui_app.models.telemetry import TelemetrySnapshot
from lcars_gui_app.views.components.lcars_sections import (
    LcarsMeter,
    SectionedPanel,
    align_meters,
)
from lcars_gui_app.views.formatting import format_rate
from lcars_gui_app.views.layout_tokens import LCARS_AMBER, LCARS_GOLD, LCARS_LAVENDER

INTERFACE_REFRESH_MS = 3000
CONNECTION_CHECK_MS = 15000
TRAFFIC_SCALE_FLOOR = 1024**2  # bars are relative to at least 1 MB/s
UP_COLOR = "#33AA55"
DOWN_COLOR = "#CC2222"
ACTION_BUTTON_QSS = f"""
    QPushButton {{
        background: {LCARS_AMBER};
        color: #000000;
        font-size: 14px;
        font-weight: bold;
        border: none;
        border-radius: 14px;
        padding: 6px 18px;
    }}
    QPushButton:hover {{
        background: {LCARS_GOLD};
    }}
    QPushButton:disabled {{
        background: #555555;
    }}
"""


class NetworkPanel(SectionedPanel):
    """Live network status with a Wi-Fi switch.

    Slow checks (internet latency, nmcli) run on a background thread and report
    back through checks_finished, so the window never freezes while waiting.

    Attributes:
        checks_finished: Emitted with (latency_ms or None, WifiStatus) when a
            background check completes.
    """

    checks_finished = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Build the four sections and start the refresh timers.

        Args:
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self._interfaces: list[InterfaceInfo] = []
        self._wifi = WifiStatus(available=False)
        self._check_running = False
        self._peak_rx = float(TRAFFIC_SCALE_FLOOR)
        self._peak_tx = float(TRAFFIC_SCALE_FLOOR)

        # Interfaces
        interfaces = self.add_section("INTERFACES")
        self._interface_grid = QGridLayout()
        self._interface_grid.setHorizontalSpacing(24)
        self._interface_grid.setVerticalSpacing(6)
        interfaces.addLayout(self._interface_grid)

        # Traffic
        traffic = self.add_section("TRAFFIC")
        self._download_meter = LcarsMeter("DOWNLOAD")
        self._upload_meter = LcarsMeter("UPLOAD")
        traffic.addWidget(self._download_meter)
        traffic.addWidget(self._upload_meter)
        self._traffic_info = self.info_label("ACTIVE: --")
        traffic.addWidget(self._traffic_info)

        # Connection
        connection = self.add_section("CONNECTION")
        self._internet_label = self.info_label("INTERNET: CHECKING…")
        self._latency_label = self.info_label("LATENCY: --")
        self._last_check_label = self.info_label("LAST CHECK: --")
        self._rescan_button = QPushButton("RE-SCAN")
        self._rescan_button.setStyleSheet(ACTION_BUTTON_QSS)
        self._rescan_button.clicked.connect(self._on_rescan_clicked)
        for widget in (
            self._internet_label,
            self._latency_label,
            self._last_check_label,
            self._rescan_button,
        ):
            connection.addWidget(widget)

        # Wi-Fi
        wifi = self.add_section("WI-FI")
        self._wifi_state_label = self.info_label("WI-FI: CHECKING…")
        self._wifi_network_label = self.info_label("NETWORK: --")
        self._signal_meter = LcarsMeter("SIGNAL")
        self._wifi_button = QPushButton("TURN WI-FI OFF")
        self._wifi_button.setStyleSheet(ACTION_BUTTON_QSS)
        self._wifi_button.setEnabled(False)  # until the first check finishes
        self._wifi_button.clicked.connect(self._toggle_wifi)
        for widget in (
            self._wifi_state_label,
            self._wifi_network_label,
            self._signal_meter,
            self._wifi_button,
        ):
            wifi.addWidget(widget)

        self.finish_sections()

        self.checks_finished.connect(self._on_checks_finished)

        self._interface_timer = QTimer(self)
        self._interface_timer.setInterval(INTERFACE_REFRESH_MS)
        self._interface_timer.timeout.connect(self._refresh_interfaces)
        self._interface_timer.start()

        self._check_timer = QTimer(self)
        self._check_timer.setInterval(CONNECTION_CHECK_MS)
        self._check_timer.timeout.connect(self._run_checks)
        self._check_timer.start()

        self._refresh_interfaces()
        self._run_checks()

    def update_snapshot(self, snapshot: TelemetrySnapshot) -> None:
        """Update the traffic meters from a telemetry snapshot.

        Args:
            snapshot: Latest reading from the telemetry collector.
        """
        network = snapshot.network
        rx = network.rx_bytes_per_sec
        tx = network.tx_bytes_per_sec
        # Bars show traffic relative to the busiest moment seen this session
        self._peak_rx = max(self._peak_rx, rx or 0.0)
        self._peak_tx = max(self._peak_tx, tx or 0.0)
        self._download_meter.set_reading(
            None if rx is None else rx / self._peak_rx * 100.0, format_rate(rx)
        )
        self._upload_meter.set_reading(
            None if tx is None else tx / self._peak_tx * 100.0, format_rate(tx)
        )
        align_meters((self._download_meter, self._upload_meter))
        active = ", ".join(network.active_interfaces) or "NONE"
        self._traffic_info.setText(f"ACTIVE: {active}")

    def _refresh_interfaces(self) -> None:
        """Re-read the adapters and redraw the table only if something changed."""
        interfaces = read_interfaces()
        if interfaces == self._interfaces:
            return
        self._interfaces = interfaces

        while self._interface_grid.count():
            item = self._interface_grid.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()

        headers = ("ADAPTER", "STATUS", "IPV4", "MAC", "SPEED")
        for column, text in enumerate(headers):
            self._interface_grid.addWidget(
                self._cell(text, LCARS_LAVENDER, bold=True), 0, column
            )
        for row, info in enumerate(interfaces, start=1):
            speed = f"{info.speed_mbps} Mb/s" if info.speed_mbps else "--"
            cells = (
                self._cell(info.name, LCARS_AMBER, bold=True),
                self._cell(
                    "UP" if info.is_up else "DOWN",
                    UP_COLOR if info.is_up else DOWN_COLOR,
                    bold=True,
                ),
                self._cell(info.ipv4 or "--", LCARS_GOLD),
                self._cell(info.mac or "--", LCARS_GOLD),
                self._cell(speed, LCARS_GOLD),
            )
            for column, cell in enumerate(cells):
                self._interface_grid.addWidget(cell, row, column)

    def _on_rescan_clicked(self) -> None:
        """Run a fresh connection and Wi-Fi check now."""
        # Not connected straight to _run_checks: clicked() sends a bool that
        # would be taken as wifi_target and switch the Wi-Fi off
        self._run_checks()

    def _run_checks(self, wifi_target: bool | None = None) -> None:
        """Start a background connection and Wi-Fi check.

        Args:
            wifi_target: If set, turn Wi-Fi on (True) or off (False) first.
        """
        if self._check_running:
            return
        self._check_running = True
        self._rescan_button.setEnabled(False)
        self._rescan_button.setText("SCANNING…")
        self._wifi_button.setEnabled(False)
        threading.Thread(
            target=self._check_worker, args=(wifi_target,), daemon=True
        ).start()

    def _check_worker(self, wifi_target: bool | None) -> None:
        """Do the slow work off the GUI thread, then report back with a signal.

        Args:
            wifi_target: If set, turn Wi-Fi on (True) or off (False) first.
        """
        if wifi_target is not None:
            set_wifi_enabled(wifi_target)
            time.sleep(2.0)  # give NetworkManager time to (dis)connect
        result = (measure_latency_ms(), read_wifi_status())
        try:
            self.checks_finished.emit(result)  # queued to the GUI thread
        except RuntimeError:
            pass  # the window closed while we were checking

    def _on_checks_finished(self, result: tuple[float | None, WifiStatus]) -> None:
        """Show the results of a background check (runs on the GUI thread).

        Args:
            result: (latency in ms or None, Wi-Fi status).
        """
        latency, wifi = result
        self._check_running = False
        self._rescan_button.setEnabled(True)
        self._rescan_button.setText("RE-SCAN")

        if latency is None:
            self._internet_label.setText("INTERNET: UNREACHABLE")
            self._latency_label.setText("LATENCY: --")
        else:
            self._internet_label.setText("INTERNET: REACHABLE")
            self._latency_label.setText(f"LATENCY: {latency:.0f} ms")
        self._last_check_label.setText(f"LAST CHECK: {time.strftime('%H:%M:%S')}")
        self._show_wifi(wifi)

    def _show_wifi(self, wifi: WifiStatus) -> None:
        """Update the Wi-Fi section.

        Args:
            wifi: Latest Wi-Fi status.
        """
        self._wifi = wifi
        if not wifi.available:
            self._wifi_state_label.setText("WI-FI: UNAVAILABLE (nmcli NOT FOUND)")
            self._wifi_network_label.setText("NETWORK: --")
            self._signal_meter.set_reading(None, "--")
            self._wifi_button.setEnabled(False)
            return

        self._wifi_state_label.setText(f"WI-FI: {'ON' if wifi.enabled else 'OFF'}")
        self._wifi_network_label.setText(f"NETWORK: {wifi.ssid or 'NOT CONNECTED'}")
        if wifi.signal_percent is None:
            self._signal_meter.set_reading(None, "--")
        else:
            self._signal_meter.set_reading(
                wifi.signal_percent, f"{wifi.signal_percent}%", invert_level=True
            )
        self._wifi_button.setText("TURN WI-FI OFF" if wifi.enabled else "TURN WI-FI ON")
        self._wifi_button.setEnabled(wifi.enabled is not None)

    def _toggle_wifi(self) -> None:
        """Switch the Wi-Fi radio to the opposite of its current state."""
        if self._wifi.enabled is None:
            return
        self._run_checks(wifi_target=not self._wifi.enabled)

    @staticmethod
    def _cell(text: str, color: str, bold: bool = False) -> QLabel:
        """Create one interface-table cell.

        Args:
            text: Cell text.
            color: Text color.
            bold: Whether to use bold text.

        Returns:
            The styled label.
        """
        label = QLabel(text)
        weight = " font-weight: bold;" if bold else ""
        label.setStyleSheet(f"color: {color}; font-size: 14px;{weight}")
        return label


# This was built by referencing the following documentation:
# QGridLayout, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QGridLayout.html
# Signals across threads (queued connections), find it here:
# https://doc.qt.io/qt-6/threads-qobject.html#signals-and-slots-across-threads
