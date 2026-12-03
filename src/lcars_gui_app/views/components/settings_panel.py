"""Settings page with SOUND, GENERAL, DISPLAY and TIME sections."""

from PySide6.QtCore import Qt, QTime
from PySide6.QtMultimedia import QMediaDevices
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QPushButton,
    QSlider,
    QWidget,
)

from lcars_gui_app.core.app_settings import (
    CLOCK_24H,
    DEFAULTS,
    OPERATOR_NAME,
    REDUCE_MOTION,
    SHOW_SECONDS,
    SOUND_ENABLED,
    SOUND_VOLUME,
    START_FULLSCREEN,
    START_PAGE,
    START_PAGES,
    AppSettings,
    clock_format,
)
from lcars_gui_app.views.components.lcars_sections import SectionedPanel

LABEL_QSS = "color: #FFCC99; font-weight: bold;"
CHECKBOX_QSS = "color: #FFCC99; font-weight: bold; font-size: 16px;"
COMBO_QSS = """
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
"""
LINE_EDIT_QSS = """
    QLineEdit {
        background-color: #000000;
        color: #FF9900;
        border: 2px solid #C08BC0;
        border-radius: 4px;
        padding: 6px;
        font-weight: bold;
    }
    QLineEdit:focus {
        border-color: #FF9933;
    }
"""


class SettingsPanel(SectionedPanel):
    """Settings page; every change is saved and announced through AppSettings."""

    def __init__(
        self,
        audio_engine=None,
        settings: AppSettings | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Build the sections and show the saved values.

        Args:
            audio_engine: Shared AudioEngine, or None to disable sound controls.
            settings: Shared AppSettings; a default one is created if omitted.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self.audio = audio_engine
        self.settings = settings or AppSettings(parent=self)

        self._build_sound_section()
        self._build_general_section()
        self._build_display_section()
        self._build_time_section()
        self.finish_sections()

        # Apply the saved sound settings to the engine once at startup
        self._apply_sound()

    # SOUND
    def _build_sound_section(self) -> None:
        """Sound on/off, master volume, output device and a test button."""
        section = self.add_section("SOUND")

        self.sound_checkbox = QCheckBox("Sound Enabled")
        self.sound_checkbox.setStyleSheet(CHECKBOX_QSS)
        self.sound_checkbox.setChecked(bool(self.settings.get(SOUND_ENABLED)))
        self.sound_checkbox.toggled.connect(self._on_sound_toggled)
        section.addWidget(self.sound_checkbox)

        vol_row = QHBoxLayout()
        vol_row.addWidget(self._label("VOLUME"))
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(round(float(self.settings.get(SOUND_VOLUME)) * 100))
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
        self.volume_value = QLabel(f"{self.volume_slider.value()}%")
        self.volume_value.setStyleSheet(
            "color: #FF9900; font-weight: bold; min-width: 40px;"
        )
        vol_row.addWidget(self.volume_value)
        section.addLayout(vol_row)

        out_row = QHBoxLayout()
        out_row.setSpacing(12)
        out_row.addWidget(self._label("AUDIO OUTPUT"))
        self.device_combo = self._combo()
        self.device_combo.setMinimumWidth(300)
        self._populate_devices()
        self.device_combo.currentIndexChanged.connect(self._on_device_changed)
        out_row.addWidget(self.device_combo, stretch=1)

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
        out_row.addWidget(self.test_btn)
        section.addLayout(out_row)

    def _populate_devices(self) -> None:
        """Fill the output dropdown and select the system default."""
        self.device_combo.clear()
        for device in QMediaDevices.audioOutputs():
            self.device_combo.addItem(device.description(), device)
        index = self.device_combo.findData(QMediaDevices.defaultAudioOutput())
        if index >= 0:
            self.device_combo.setCurrentIndex(index)

    def _on_sound_toggled(self, checked: bool) -> None:
        """Save the sound on/off choice and mute or unmute every sound.

        Args:
            checked: True when sound is enabled.
        """
        self.settings.set(SOUND_ENABLED, checked)
        self._apply_sound()

    def _on_volume_changed(self, value: int) -> None:
        """Save the master volume and apply it.

        Args:
            value: Slider position from 0 to 100.
        """
        self.volume_value.setText(f"{value}%")
        self.settings.set(SOUND_VOLUME, value / 100.0)
        self._apply_sound()

    def _apply_sound(self) -> None:
        """Push the saved volume and on/off state to the audio engine."""
        if self.audio is None:
            return
        self.audio.set_master_volume(float(self.settings.get(SOUND_VOLUME)))
        self.audio.set_muted(not self.settings.get(SOUND_ENABLED))

    def _on_device_changed(self, index: int) -> None:
        """Send all sounds to the chosen output device.

        Args:
            index: Selected dropdown row.
        """
        device = self.device_combo.itemData(index)
        if device is not None and self.audio is not None:
            self.audio.set_output_device(device)

    def _on_test(self) -> None:
        """Play a short sound (silent when sound is disabled)."""
        if self.audio is not None:
            self.audio.play("click")

    # GENERAL
    def _build_general_section(self) -> None:
        """Operator name for the top bar and the page shown at startup."""
        section = self.add_section("GENERAL")

        name_row = QHBoxLayout()
        name_row.addWidget(self._label("OPERATOR NAME"))
        self.operator_edit = QLineEdit(str(self.settings.get(OPERATOR_NAME)))
        self.operator_edit.setMaxLength(40)
        self.operator_edit.setStyleSheet(LINE_EDIT_QSS)
        # Save when the user presses Enter or leaves the field, not every key
        self.operator_edit.editingFinished.connect(self._on_operator_edited)
        name_row.addWidget(self.operator_edit, stretch=1)
        section.addLayout(name_row)

        page_row = QHBoxLayout()
        page_row.addWidget(self._label("START PAGE"))
        self.start_page_combo = self._combo()
        self.start_page_combo.addItems(START_PAGES)
        self.start_page_combo.setCurrentText(str(self.settings.get(START_PAGE)))
        self.start_page_combo.currentTextChanged.connect(self._on_start_page_changed)
        page_row.addWidget(self.start_page_combo, stretch=1)
        section.addLayout(page_row)

    def _on_operator_edited(self) -> None:
        """Save the operator name, falling back to the default if left empty."""
        name = self.operator_edit.text().strip()
        if not name:
            name = str(DEFAULTS[OPERATOR_NAME])
            self.operator_edit.setText(name)
        self.settings.set(OPERATOR_NAME, name)

    def _on_start_page_changed(self, page: str) -> None:
        """Save which page opens at startup.

        Args:
            page: One of START_PAGES.
        """
        self.settings.set(START_PAGE, page)

    # DISPLAY
    def _build_display_section(self) -> None:
        """Full-screen at startup and reduced animation."""
        section = self.add_section("DISPLAY")
        section.addWidget(
            self._setting_checkbox("Start in full-screen", START_FULLSCREEN)
        )
        section.addWidget(
            self._setting_checkbox("Reduce motion (pause animations)", REDUCE_MOTION)
        )

    # TIME
    def _build_time_section(self) -> None:
        """Clock style for the top bar, with a live preview."""
        section = self.add_section("TIME")
        section.addWidget(self._setting_checkbox("24-hour clock", CLOCK_24H))
        section.addWidget(self._setting_checkbox("Show seconds", SHOW_SECONDS))
        self.clock_preview = self._label("")
        section.addWidget(self.clock_preview)
        self.settings.changed.connect(self._update_clock_preview)
        self._update_clock_preview(CLOCK_24H)

    def _update_clock_preview(self, key: str) -> None:
        """Show what the top-bar clock will look like.

        Args:
            key: The setting that changed; only clock settings matter here.
        """
        if key not in (CLOCK_24H, SHOW_SECONDS):
            return
        fmt = clock_format(
            bool(self.settings.get(CLOCK_24H)), bool(self.settings.get(SHOW_SECONDS))
        )
        self.clock_preview.setText(f"PREVIEW: {QTime.currentTime().toString(fmt)}")

    # Helpers
    def _setting_checkbox(self, text: str, key: str) -> QCheckBox:
        """Create a checkbox that shows and saves one True/False setting.

        Args:
            text: Checkbox label.
            key: AppSettings key it controls.

        Returns:
            The connected checkbox.
        """
        checkbox = QCheckBox(text)
        checkbox.setStyleSheet(CHECKBOX_QSS)
        checkbox.setChecked(bool(self.settings.get(key)))
        checkbox.toggled.connect(lambda checked: self.settings.set(key, checked))
        return checkbox

    @staticmethod
    def _label(text: str) -> QLabel:
        """Create a row label.

        Args:
            text: Label text.

        Returns:
            The styled label.
        """
        label = QLabel(text)
        label.setStyleSheet(LABEL_QSS)
        return label

    @staticmethod
    def _combo() -> QComboBox:
        """Create an LCARS-styled dropdown with readable list items.

        Returns:
            The styled combo box.
        """
        combo = QComboBox()
        combo.setView(QListView(combo))
        combo.setStyleSheet(COMBO_QSS)
        return combo


# This was built by referencing the following Qt documentation:
# QLineEdit, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QLineEdit.html
# QCheckBox, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QCheckBox.html
