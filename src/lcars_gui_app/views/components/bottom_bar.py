"""Bottom bar with POWER button, live telemetry readouts and release number."""

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from lcars_gui_app import __version__
from lcars_gui_app.views.layout_tokens import LCARS_AMBER, LCARS_GOLD

READOUT_BG = "#6B4C6B"
POWER_CONFIRM_MS = 4000  # time allowed for the confirming second press (4 seconds)


class BottomBar(QWidget):
    """LCARS footer: POWER, CORE TEMP / CPU / MEM readouts, release number.

    Attributes:
        power_armed: Emitted when the user presses the POWER button once.
        power_confirmed: Emitted when the user confirms with a second press.
    """

    power_armed = Signal()
    power_confirmed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Build the bar.

        Args:
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self.setFixedHeight(50)
        self._core_temp_has_reading: bool | None = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.power_btn = QPushButton("POWER")
        self.power_btn.setFixedWidth(150)
        self.power_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #FF2222;
                font-size: 26px;
                font-weight: bold;
                border: none;
            }
            QPushButton:hover {
                color: #FF6666;
            }
            QPushButton[armed="true"] {
                color: #FFCC00;
            }
        """)
        self.power_btn.clicked.connect(self._on_power_pressed)

        # A first press arms POWER; it disarms itself if not confirmed in time
        self._power_armed = False
        self._power_timer = QTimer(self)
        self._power_timer.setSingleShot(True)
        self._power_timer.setInterval(POWER_CONFIRM_MS)
        self._power_timer.timeout.connect(self._disarm_power)

        # Readouts replace the old "Misc" block
        readouts = QWidget()
        readouts.setStyleSheet(f"background: {READOUT_BG};")
        readout_row = QHBoxLayout(readouts)
        readout_row.setContentsMargins(12, 0, 12, 0)
        readout_row.setSpacing(12)

        self._core_temp_label = self._make_readout("CORE TEMP: OFFLINE")
        self._cpu_label = self._make_readout("CPU: --.-%")
        self._memory_label = self._make_readout("MEM: --.- / --.- GiB")
        for label in (self._core_temp_label, self._cpu_label, self._memory_label):
            readout_row.addWidget(label, stretch=1)

        release = QLabel(f"Release Version: {__version__}")
        release.setAlignment(Qt.AlignmentFlag.AlignCenter)
        release.setStyleSheet(
            "background:#8B6B8B; color:white; font-weight:bold; padding:8px;"
        )

        layout.addWidget(self.power_btn)
        layout.addWidget(readouts, 3)
        layout.addWidget(release, 2)

    def bind_viewmodel(self, viewmodel: object) -> None:
        """Show the view model's current readings and follow its updates.

        Args:
            viewmodel: TelemetryViewModel (or anything with the same signals).
        """
        bindings = (
            ("core_temp_text", "core_temp_changed", self.set_core_temp),
            ("cpu_text", "cpu_changed", self.set_cpu_text),
            ("memory_text", "memory_changed", self.set_memory_text),
        )
        for text_attr, signal_name, slot in bindings:
            text = getattr(viewmodel, text_attr, None)
            if text:
                slot(str(text))
            signal = getattr(viewmodel, signal_name, None)
            if signal is not None and hasattr(signal, "connect"):
                signal.connect(slot)

    def set_core_temp(self, text: str) -> None:
        """Show a core temperature reading, gold when live and amber when offline.

        Args:
            text: Formatted readout, e.g. "CORE TEMP: 63.0°C".
        """
        self._core_temp_label.setText(text)
        has_reading = "OFFLINE" not in text.upper()
        if has_reading == self._core_temp_has_reading:
            return  # same color as before: only the text changed
        self._core_temp_has_reading = has_reading
        self._core_temp_label.setStyleSheet(
            self._readout_style(LCARS_GOLD if has_reading else LCARS_AMBER)
        )

    def set_cpu_text(self, text: str) -> None:
        """Update the CPU usage readout.

        Args:
            text: Formatted readout, e.g. "CPU: 4.2%".
        """
        self._cpu_label.setText(text)

    def set_memory_text(self, text: str) -> None:
        """Update the memory usage readout.

        Args:
            text: Formatted readout, e.g. "MEM: 8.0/31.1 GiB (26%)".
        """
        self._memory_label.setText(text)

    def _on_power_pressed(self) -> None:
        """First press asks for confirmation; a second press powers off."""
        if self._power_armed:
            self._disarm_power()
            self.power_confirmed.emit()
            return
        self._set_power_armed(True)
        self._power_timer.start()
        self.power_armed.emit()

    def _disarm_power(self) -> None:
        """Cancel a pending power-off and restore the POWER button."""
        self._power_timer.stop()
        self._set_power_armed(False)

    def _set_power_armed(self, armed: bool) -> None:
        """Switch the POWER button between its normal and confirm looks.

        Args:
            armed: True while waiting for the confirming second press.
        """
        self._power_armed = armed
        self.power_btn.setText("CONFIRM?" if armed else "POWER")
        self.power_btn.setProperty("armed", armed)
        # Re-apply the stylesheet so the [armed="true"] rule takes effect
        self.power_btn.style().unpolish(self.power_btn)
        self.power_btn.style().polish(self.power_btn)

    def _make_readout(self, text: str) -> QLabel:
        """Create one centered readout label.

        Args:
            text: Initial text.

        Returns:
            The styled label.
        """
        label = QLabel(text)
        label.setMinimumWidth(0)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet(self._readout_style("#FFFFFF"))
        return label

    @staticmethod
    def _readout_style(color: str) -> str:
        """Return the stylesheet for a readout label in the given text color.

        Args:
            color: Text color.

        Returns:
            Stylesheet string.
        """
        return (
            f"color: {color}; background: transparent;"
            " font-size: 16px; font-weight: bold;"
        )
