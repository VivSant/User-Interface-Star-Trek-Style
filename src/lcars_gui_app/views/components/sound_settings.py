"""Sound settings panel: choose which output device LCARS sounds play on."""

from PySide6.QtMultimedia import QAudioDevice
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QListView,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from lcars_gui_app.core.audio_engine import AudioEngine
from lcars_gui_app.views.layout_tokens import (
    CONTROL_MIN_HEIGHT,
    FONT_SIZE_BODY,
    FONT_SIZE_HEADER,
    LCARS_AMBER,
    LCARS_BG,
    LCARS_GOLD,
    LCARS_LAVENDER,
)

SYSTEM_DEFAULT_LABEL = "System default"
TEST_SOUND_NAME = "power"


class SoundSettingsPanel(QWidget):
    """Dropdown of audio outputs plus a test button, bound to an AudioEngine.

    The list refreshes when devices are plugged in or removed, and the
    selection follows the engine if it switches devices on its own.
    """

    def __init__(self, audio: AudioEngine, parent: QWidget | None = None) -> None:
        """Build the panel and load the current device list.

        Args:
            audio: Shared audio engine whose output this panel controls.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self._audio = audio
        # Parallel to the dropdown rows; None means "System default"
        self._devices: list[QAudioDevice | None] = []

        title = QLabel("SOUND", self)
        title.setStyleSheet(
            f"color: {LCARS_AMBER}; font-size: {FONT_SIZE_HEADER * 2}px;"
            " font-weight: bold;"
        )

        output_label = QLabel("AUDIO OUTPUT", self)
        output_label.setStyleSheet(
            f"color: {LCARS_GOLD}; font-size: {FONT_SIZE_BODY}px; font-weight: bold;"
        )

        self._device_combo = QComboBox(self)
        self._device_combo.setView(QListView(self._device_combo))
        self._device_combo.setMinimumHeight(CONTROL_MIN_HEIGHT)
        self._device_combo.setStyleSheet(
            f"QComboBox {{ background: {LCARS_LAVENDER}; color: {LCARS_BG};"
            f" font-size: {FONT_SIZE_BODY}px; font-weight: bold;"
            " border: none; border-radius: 12px; padding: 0 12px; }"
            f"QComboBox QAbstractItemView {{ background: {LCARS_BG};"
            f" border: 2px solid {LCARS_LAVENDER}; outline: none; }}"
            f"QComboBox QAbstractItemView::item {{ color: {LCARS_AMBER};"
            " min-height: 32px; padding: 0 12px; }"
            f"QComboBox QAbstractItemView::item:selected {{"
            f" background: {LCARS_LAVENDER}; color: {LCARS_BG}; }}"
        )

        self._test_button = QPushButton("TEST", self)
        self._test_button.setMinimumHeight(CONTROL_MIN_HEIGHT)
        self._test_button.setStyleSheet(
            f"QPushButton {{ background: {LCARS_AMBER}; color: {LCARS_BG};"
            " font-weight: bold; border: none; border-radius: 12px;"
            " padding: 0 20px; }"
            "QPushButton:pressed { background: #ffffff; }"
        )

        row = QHBoxLayout()
        row.addWidget(output_label)
        row.addWidget(self._device_combo, stretch=1)
        row.addWidget(self._test_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        layout.addWidget(title)
        layout.addLayout(row)
        layout.addStretch()

        self._device_combo.currentIndexChanged.connect(self._on_selection_changed)
        self._test_button.clicked.connect(self._on_test_clicked)
        self._audio.outputs_changed.connect(self._reload_devices)
        self._audio.output_changed.connect(self._sync_selection)

        self._reload_devices()

    def _reload_devices(self) -> None:
        """Rebuild the dropdown from the devices Qt can currently see."""
        self._devices = [None, *self._audio.output_devices()]

        self._device_combo.blockSignals(True)
        self._device_combo.clear()
        self._device_combo.addItem(SYSTEM_DEFAULT_LABEL)
        for device in self._devices[1:]:
            self._device_combo.addItem(device.description())
        self._device_combo.blockSignals(False)

        self._sync_selection()

    def _sync_selection(self, _device: object = None) -> None:
        """Select the dropdown row that matches the engine's active output.

        Args:
            _device: Unused; accepts the engine's output_changed argument.
        """
        index = 0
        if not self._audio.follows_system_default():
            current_id = self._audio.current_output().id()
            for row, device in enumerate(self._devices):
                if device is not None and device.id() == current_id:
                    index = row
                    break

        # Changing the row from code must not loop back into the engine
        self._device_combo.blockSignals(True)
        self._device_combo.setCurrentIndex(index)
        self._device_combo.blockSignals(False)

    def _on_selection_changed(self, index: int) -> None:
        """Send all sounds to the device the user picked.

        Args:
            index: Newly selected dropdown row.
        """
        if 0 <= index < len(self._devices):
            self._audio.set_output_device(self._devices[index])

    def _on_test_clicked(self) -> None:
        """Play a short sound on the selected output."""
        self._audio.play(TEST_SOUND_NAME)


# This was built by referencing the following Qt documentation:
# QComboBox, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QComboBox.html
# QMediaDevices, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtMultimedia/QMediaDevices.html
