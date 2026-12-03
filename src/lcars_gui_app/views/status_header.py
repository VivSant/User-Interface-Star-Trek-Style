"""Top LCARS status bar and telemetry readout widget."""

import socket

from PySide6.QtCore import Qt, QTime, QTimer, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from lcars_gui_app.viewmodels.telemetry_vm import TelemetryViewModel
from lcars_gui_app.views.layout_tokens import (
    GAP_COMPACT,
    LCARS_LAVENDER,
)

CONDITION_COLORS = {
    "GREEN": ("#33AA55", "#FFFFFF"),
    "YELLOW": ("#FFCC00", "#000000"),
    "RED": ("#CC2222", "#FFFFFF"),
}


def _probe_network_status() -> str:
    """Check basic outbound network reachability with a short timeout.

    Returns:
        Formatted network status string for the LCARS header block.
    """
    hosts = [("1.1.1.1", 53), ("8.8.8.8", 53)]
    for host, port in hosts:
        try:
            with socket.create_connection((host, port), timeout=1.5):
                return "NETWORK: CONNECTED"
        except OSError:
            continue
    return "NETWORK: OFFLINE"


class LcarsStatusHeader(QWidget):
    """Top LCARS status block strip and telemetry readout bound to ViewModel."""

    network_offline = Signal()

    def __init__(
        self,
        viewmodel: TelemetryViewModel,
        parent: QWidget | None = None,
    ) -> None:
        """Initialize the LCARS status header with telemetry and network blocks."""
        super().__init__(parent)
        self.setObjectName("lcarsStatusHeader")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._viewmodel_drives_clock = False
        self._clock_format = "HH:mm:ss"
        self._viewmodel_drives_network = False
        self._last_network_status = ""

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(GAP_COMPACT)

        blocks_row = QHBoxLayout()
        blocks_row.setContentsMargins(0, 0, 0, 0)
        blocks_row.setSpacing(GAP_COMPACT)

        self._network_block = self._make_block("NETWORK: CHECKING", "#3366ff")
        self._condition_block = self._make_block("CONDITION: GREEN", "#33AA55")
        self._operator_block = self._make_block("Star Commander Morris", "#886688")
        self._clock_block = self._make_block(
            QTime.currentTime().toString(self._clock_format),
            LCARS_LAVENDER,
        )

        blocks_row.addWidget(self._network_block, stretch=2)
        blocks_row.addWidget(self._condition_block, stretch=2)
        blocks_row.addWidget(self._operator_block, stretch=2)
        blocks_row.addWidget(self._clock_block, stretch=1)

        root_layout.addLayout(blocks_row)

        self._bind_viewmodel(viewmodel)
        self._setup_timers()

    @staticmethod
    def _block_style(fill_color: str, text_color: str = "#ffffff") -> str:
        """Return the stylesheet for a header block.

        Args:
            fill_color: Background color.
            text_color: Text color.

        Returns:
            Stylesheet string.
        """
        return (
            f"background-color: {fill_color}; color: {text_color}; "
            "font-weight: bold; border-radius: 6px; padding: 0 8px;"
        )

    def _make_block(self, text: str, fill_color: str) -> QLabel:
        label = QLabel(text, self)
        label.setMinimumWidth(0)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setFrameShape(QFrame.Shape.NoFrame)
        label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        label.setFixedHeight(44)
        label.setStyleSheet(self._block_style(fill_color))
        return label

    def _bind_viewmodel(self, viewmodel: TelemetryViewModel) -> None:
        for attr_name in ("operator_label", "commander_name", "operator_name"):
            value = getattr(viewmodel, attr_name, None)
            if value:
                self.set_operator_label(str(value))
                break

        network_text = getattr(viewmodel, "network_status", None)
        if network_text:
            self._viewmodel_drives_network = True
            self.set_network_status(str(network_text))

        metadata_text = getattr(viewmodel, "metadata_status", None)
        if metadata_text:
            self.set_metadata_status(str(metadata_text))

        clock_text = getattr(viewmodel, "clock_text", None)
        if clock_text:
            self._viewmodel_drives_clock = True
            self.set_clock_text(str(clock_text))

        signal_map = {
            "network_status_changed": self._on_vm_network_status,
            "condition_changed": self.set_condition,
            "operator_label_changed": self.set_operator_label,
            "clock_text_changed": self._on_vm_clock_text,
        }
        for signal_name, slot in signal_map.items():
            sig = getattr(viewmodel, signal_name, None)
            if sig is not None and hasattr(sig, "connect"):
                sig.connect(slot)

    def _setup_timers(self) -> None:
        self._clock_timer = QTimer(self)
        self._clock_timer.setInterval(1000)
        self._clock_timer.timeout.connect(self._tick_clock)
        self._clock_timer.start()

        QTimer.singleShot(0, self._refresh_network_status)
        self._network_timer = QTimer(self)
        self._network_timer.setInterval(15_000)  # check every 15 seconds
        self._network_timer.timeout.connect(self._refresh_network_status)
        self._network_timer.start()

    def _tick_clock(self) -> None:
        if not self._viewmodel_drives_clock:
            self._clock_block.setText(QTime.currentTime().toString(self._clock_format))

    def _refresh_network_status(self) -> None:
        if not self._viewmodel_drives_network:
            status = _probe_network_status()
            self._network_block.setText(status)

            # Only alert when we transition to OFFLINE
            if (
                "OFFLINE" in status.upper()
                and "OFFLINE" not in self._last_network_status.upper()
            ):
                self.network_offline.emit()

            self._last_network_status = status

    def _on_vm_clock_text(self, text: str) -> None:
        self._viewmodel_drives_clock = True
        self.set_clock_text(text)

    def _on_vm_network_status(self, text: str) -> None:
        self._viewmodel_drives_network = True
        self.set_network_status(text)

    def set_network_status(self, text: str) -> None:
        """Update the network status block with the given text."""
        self._network_block.setText(text)

    def set_condition(self, level: str) -> None:
        """Show the ship condition and color the block to match.

        Args:
            level: "GREEN", "YELLOW" or "RED".
        """
        fill, text = CONDITION_COLORS.get(level, CONDITION_COLORS["GREEN"])
        self._condition_block.setText(f"CONDITION: {level}")
        self._condition_block.setStyleSheet(self._block_style(fill, text))

    def set_operator_label(self, text: str) -> None:
        """Update the operator label block with the given text."""
        self._operator_block.setText(text)

    def set_clock_format(self, fmt: str) -> None:
        """Change how the clock block shows the time.

        Args:
            fmt: QTime format string, e.g. "HH:mm:ss" or "h:mm AP".
        """
        self._clock_format = fmt
        self._tick_clock()

    def set_clock_text(self, text: str) -> None:
        """Update the clock block with the given text."""
        self._clock_block.setText(text)
