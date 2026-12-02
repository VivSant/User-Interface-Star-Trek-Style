"""Main Window for the LCARS GUI application."""

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QMainWindow,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
)

from lcars_gui_app.views.components.nav_button import NavButton
from lcars_gui_app.views.components.bottom_bar import BottomBar
from lcars_gui_app.viewmodels.telemetry_vm import TelemetryViewModel
from lcars_gui_app.views.layout_tokens import GAP_COMPACT, LCARS_BG, LayoutTier
from lcars_gui_app.views.outer_shell import LcarsOuterShell
from lcars_gui_app.views.panel_grid import LcarsPanelGrid
from lcars_gui_app.views.status_header import LcarsStatusHeader
from lcars_gui_app.core.boot_sequence import BootSequence


class LcarsMainWindow(QMainWindow):
    """Main LCARS application window bound to TelemetryViewModel."""

    def __init__(
        self,
        viewmodel: TelemetryViewModel,
        panel_grid: LcarsPanelGrid | None = None,
        audio_engine=None,
        explorer_panel=None,
        settings_panel=None,
        about_panel=None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("LCARS Main Terminal")
        self.setStyleSheet(f"background-color: {LCARS_BG};")

        self.viewmodel = viewmodel
        self.panel_grid = panel_grid or LcarsPanelGrid(self)
        self.outer_shell = LcarsOuterShell(self)
        self.audio = audio_engine
        self.outer_shell.set_content_widget(self.panel_grid)

        host = QWidget(self)
        host.setObjectName("lcarsWindowHost")
        host.setStyleSheet(f"background-color: {LCARS_BG};")

        host_layout = QVBoxLayout(host)
        host_layout.setContentsMargins(0, 0, 0, 0)
        host_layout.setSpacing(GAP_COMPACT)

        # Top status header
        self.status_header = LcarsStatusHeader(self.viewmodel, host)
        self.status_header.network_offline.connect(self._flash_red)
        host_layout.addWidget(self.status_header)

        # Middle section: Left Navigation + content
        middle = QHBoxLayout()
        middle.setSpacing(6)

        # Left Navigation
        nav_layout = QVBoxLayout()
        nav_layout.setSpacing(6)

        self.btn_file = NavButton("File Manager", "#4A9EFF")
        self.btn_devices = NavButton("Devices", "#E8E8F0")
        self.btn_network = NavButton("Network\nOptions", "#FFCC99")
        self.btn_settings = NavButton("Settings", "#FF9933")
        self.btn_about = NavButton("About", "#6B4C6B")

        nav_layout.addWidget(self.btn_file)
        nav_layout.addWidget(self.btn_devices)
        nav_layout.addWidget(self.btn_network)
        nav_layout.addWidget(self.btn_settings)
        nav_layout.addWidget(self.btn_about)
        nav_layout.addStretch()

        middle.addLayout(nav_layout)

        from PySide6.QtWidgets import QStackedWidget
        self.stack = QStackedWidget()
        self.stack.addWidget(QWidget())

        if explorer_panel:
            self.stack.addWidget(explorer_panel)
        if settings_panel:
            self.stack.addWidget(settings_panel)
        if about_panel:
            self.stack.addWidget(about_panel)

        middle.addWidget(self.stack, stretch=1)
        host_layout.addLayout(middle, stretch=1)

        # Bottom bar
        self.bottom_bar = BottomBar()
        self.bottom_bar.power_clicked.connect(self._on_power_clicked)
        host_layout.addWidget(self.bottom_bar)

        self.setCentralWidget(host)

        # Navigation connections
        self.btn_file.clicked.connect(self._on_file_clicked)
        self.btn_devices.clicked.connect(self._on_devices_clicked)
        self.btn_network.clicked.connect(self._on_network_clicked)
        self.btn_settings.clicked.connect(self._on_settings_clicked)
        self.btn_about.clicked.connect(self._on_about_clicked)

        # Shell / tier logic
        self.outer_shell.tier_changed.connect(self._on_layout_tier_changed)
        if self.outer_shell.active_tier is not None:
            self.panel_grid.set_tier(self.outer_shell.active_tier)

        # Boot Sequence
        if self.audio is not None:
            self.boot = BootSequence(self.audio)
            self.boot.message_changed.connect(self._on_boot_message)
            self.boot.finished.connect(self._on_boot_finished)
            self.boot.start()

    def _flash_red(self):
        """Flash the whole window red and play an alert sound."""
        if self.audio is not None:
            self.audio.play("alert")

        original = self.styleSheet()
        central = self.centralWidget()
        central_original = central.styleSheet() if central is not None else ""

        def flash(count):
            if count <= 0:
                self.setStyleSheet(original)
                if central is not None:
                    central.setStyleSheet(central_original)
                return
            self.setStyleSheet("background-color: #FF0000;")
            if central is not None:
                central.setStyleSheet("background-color: #FF0000;")
            
            def turn_off():
                self.setStyleSheet(original)
                if central is not None:
                    central.setStyleSheet(central_original)
                QTimer.singleShot(200, lambda: flash(count - 1))

            QTimer.singleShot(200, turn_off)

        flash(7)

    def _on_layout_tier_changed(self, tier: LayoutTier) -> None:
        self.panel_grid.set_tier(tier)

    def _on_power_clicked(self):
        if self.audio is not None:
            self.audio.play("power")
        print("POWER pressed")

    def _on_boot_message(self, message: str):
        self.status_header.set_network_status(message)

    def _on_boot_finished(self):
        self.status_header.set_network_status("NETWORK: CONNECTED")
        print("Boot sequence complete")

    def _on_file_clicked(self):
        if self.audio is not None:
            self.audio.play("space-coin")
        self.stack.setCurrentIndex(1)
        print("File Manager clicked")

    def _on_devices_clicked(self):
        if self.audio is not None:
            self.audio.play("space-coin")
        print("Devices clicked")

    def _on_network_clicked(self):
        if self.audio is not None:
            self.audio.play("space-coin")
        print("Network Options clicked")

    def _on_settings_clicked(self):
        if self.audio is not None:
            self.audio.play("space-coin")
        self.stack.setCurrentIndex(2)
        print("Settings clicked")

    def _on_about_clicked(self):
        if self.audio is not None:
            self.audio.play("space-coin")
        self.stack.setCurrentIndex(3)
        print("About clicked")

