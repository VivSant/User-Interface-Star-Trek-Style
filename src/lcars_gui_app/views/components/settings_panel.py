"""Settings panel with SOUND section and About button."""

from PySide6.QtCore import Qt
from PySide6.QtMultimedia import QMediaDevices
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QListView,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from lcars_gui_app.views.components.about_panel import AboutPanel


class SettingsPanel(QWidget):
    """Settings panel with SOUND section and About button."""

    def __init__(self, audio_engine=None, parent=None):
        """Initialize the settings panel with sound controls."""
        super().__init__(parent)
        self.audio = audio_engine
        self._sound_enabled = True
        self._volume = 1.0

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(18)

        # Title
        title = QLabel("SOUND")
        title.setStyleSheet("color: #FF9900; font-size: 28px; font-weight: bold;")
        layout.addWidget(title)

        # Sound On/Off
        self.sound_checkbox = QCheckBox("Sound Enabled")
        self.sound_checkbox.setChecked(True)
        self.sound_checkbox.setStyleSheet(
            "color: #FFCC99; font-weight: bold; font-size: 16px;"
        )
        self.sound_checkbox.stateChanged.connect(self._on_sound_toggled)
        layout.addWidget(self.sound_checkbox)

        # Volume
        vol_row = QHBoxLayout()
        vol_label = QLabel("VOLUME")
        vol_label.setStyleSheet("color: #FFCC99; font-weight: bold;")
        vol_row.addWidget(vol_label)

        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(100)
        self.volume_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 8px;
                background: #6B4C6B;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #FF9933;
                width: 18px;
                margin: -5px 0;
                border-radius: 9px;
            }
        """)
        self.volume_slider.valueChanged.connect(self._on_volume_changed)
        vol_row.addWidget(self.volume_slider, stretch=1)

        self.volume_value = QLabel("100%")
        self.volume_value.setStyleSheet(
            "color: #FF9900; font-weight: bold; min-width: 40px;"
        )
        vol_row.addWidget(self.volume_value)

        layout.addLayout(vol_row)

        # Audio output row
        row = QHBoxLayout()
        row.setSpacing(12)

        label = QLabel("AUDIO OUTPUT")
        label.setStyleSheet("color: #FFCC99; font-weight: bold;")
        row.addWidget(label)

        self.device_combo = QComboBox()
        self.device_combo.setMinimumWidth(300)
        self.device_combo.setView(QListView(self.device_combo))
        self.device_combo.setStyleSheet("""
            QComboBox {
                background-color: #C08BC0;
                color: black;
                padding: 6px;
                border-radius: 4px;
            }
            QComboBox QAbstractItemView {
                background-color: #000000;
                border: 2px solid #C08BC0;
                outline: none;
            }
            QComboBox QAbstractItemView::item {
                color: #FF9900;
                min-height: 28px;
                padding: 0 8px;
            }
            QComboBox QAbstractItemView::item:selected {
                background-color: #C08BC0;
                color: black;
            }
        """)
        self._populate_devices()
        self.device_combo.currentIndexChanged.connect(self._on_device_changed)
        row.addWidget(self.device_combo, stretch=1)

        # TEST button
        self.test_btn = QPushButton("TEST")
        self.test_btn.setFixedWidth(100)
        self.test_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9933;
                color: black;
                font-weight: bold;
                padding: 8px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #FFAA55;
            }
        """)
        self.test_btn.clicked.connect(self._on_test)
        row.addWidget(self.test_btn)

        layout.addLayout(row)

    def _populate_devices(self):
        self.device_combo.clear()
        devices = QMediaDevices.audioOutputs()
        for device in devices:
            self.device_combo.addItem(device.description(), device)

        default = QMediaDevices.defaultAudioOutput()
        index = self.device_combo.findData(default)
        if index >= 0:
            self.device_combo.setCurrentIndex(index)

    def _on_sound_toggled(self, state):
        self._sound_enabled = state == Qt.CheckState.Checked.value
        print(f"Sound enabled: {self._sound_enabled}")

    def _on_volume_changed(self, value):
        self._volume = value / 100.0
        self.volume_value.setText(f"{value}%")
        if self.audio is not None:
            for name in ["click", "boot_1", "power", "alert"]:
                if self.audio.is_loaded(name):
                    self.audio.set_volume(name, self._volume)

    def _on_device_changed(self, index):
        device = self.device_combo.itemData(index)
        if device is not None:
            if self.audio is not None:
                self.audio.set_output_device(device)
            print(f"Audio output changed to: {device.description()}")

    def _on_test(self):
        if self.audio is not None and self._sound_enabled:
            self.audio.play("click")
        else:
            print("TEST button pressed (sound disabled or no AudioEngine)")

    def _show_about(self):
        # Clear current widgets and show the About panel
        layout = self.layout()
        for i in reversed(range(layout.count())):
            item = layout.itemAt(i)
            if item.widget():
                item.widget().setParent(None)
        about = AboutPanel(self)
        layout.addWidget(about)

    def is_sound_enabled(self) -> bool:
        """Return whether sound is currently enabled."""
        return self._sound_enabled

    def get_volume(self) -> float:
        """Return the current volume level as a float between 0.0 and 1.0."""
        return self._volume
