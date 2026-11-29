"""Settings panel with SOUND section."""

from PySide6.QtMultimedia import QMediaDevices
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtCore import Qt


class SettingsPanel(QWidget):
    def __init__(self, audio_engine=None, parent=None):
        super().__init__(parent)
        self.audio = audio_engine

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Title
        title = QLabel("SOUND")
        title.setStyleSheet("color: #FF9900; font-size: 28px; font-weight: bold;")
        layout.addWidget(title)

        # Audio output row
        row = QHBoxLayout()
        row.setSpacing(12)

        label = QLabel("AUDIO OUTPUT")
        label.setStyleSheet("color: #FFCC99; font-weight: bold;")
        row.addWidget(label)

        self.device_combo = QComboBox()
        self.device_combo.setMinimumWidth(300)
        self.device_combo.setStyleSheet("""
            QComboBox {
                background-color: #C08BC0;
                color: black;
                padding: 6px;
                border-radius: 4px;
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
        layout.addStretch()

    def _populate_devices(self):
        self.device_combo.clear()
        devices = QMediaDevices.audioOutputs()
        for device in devices:
            self.device_combo.addItem(device.description(), device)

        default = QMediaDevices.defaultAudioOutput()
        index = self.device_combo.findData(default)
        if index >= 0:
            self.device_combo.setCurrentIndex(index)

    def _on_device_changed(self, index):
        device = self.device_combo.itemData(index)
        if device is not None:
            print(f"Audio output changed to: {device.description()}")

    def _on_test(self):
        if self.audio is not None:
            self.audio.play("click")
        else:
            print("TEST button pressed (no AudioEngine connected)")
