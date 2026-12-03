"""Main Window for the LCARS GUI application."""

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from lcars_gui_app.core.app_settings import (
    CLOCK_24H,
    OPERATOR_NAME,
    REDUCE_MOTION,
    SHOW_SECONDS,
    START_FULLSCREEN,
    START_PAGE,
    AppSettings,
    clock_format,
)
from lcars_gui_app.core.boot_sequence import BootSequence
from lcars_gui_app.models.telemetry import (
    LatestSnapshotMailbox,
    TelemetrySnapshot,
    TieredPsutilCollector,
)
from lcars_gui_app.viewmodels.telemetry_vm import TelemetryViewModel
from lcars_gui_app.views.components.bottom_bar import BottomBar
from lcars_gui_app.views.components.dashboard import Dashboard
from lcars_gui_app.views.components.nav_button import NavButton
from lcars_gui_app.views.layout_tokens import (
    DESIGN_HEIGHT,
    DESIGN_WIDTH,
    GAP_COMPACT,
    LCARS_BG,
    UI_SCALE_MIN,
    LayoutTier,
)
from lcars_gui_app.views.outer_shell import LcarsOuterShell
from lcars_gui_app.views.panel_grid import LcarsPanelGrid
from lcars_gui_app.views.status_header import LcarsStatusHeader
from lcars_gui_app.views.ui_scale import UiScaler


class LcarsMainWindow(QMainWindow):
    """Main LCARS application window bound to TelemetryViewModel."""

    telemetry_updated = Signal(object)  # Signal to emit telemetry updates to the UI

    def __init__(
        self,
        viewmodel: TelemetryViewModel,
        panel_grid: LcarsPanelGrid | None = None,
        audio_engine=None,
        explorer_panel=None,
        settings_panel=None,
        about_panel=None,
        devices_panel=None,
        network_panel=None,
        settings: AppSettings | None = None,
        parent: QWidget | None = None,
    ) -> None:
        """Initialize the main LCARS window with telemetry and panels."""
        super().__init__(parent)
        self.setWindowTitle("LCARS Main Terminal")
        self.setStyleSheet(f"background-color: {LCARS_BG};")

        self.viewmodel = viewmodel
        self.panel_grid = panel_grid or LcarsPanelGrid(self)
        self.outer_shell = LcarsOuterShell(self)
        self.audio = audio_engine
        self.settings = settings or AppSettings(parent=self)
        self.devices_panel = devices_panel
        self.network_panel = network_panel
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

        # Middle section: Left Navigation + stacked content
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

        # Stacked panels
        self.stack = QStackedWidget()
        self.dashboard = Dashboard()
        self.stack.addWidget(self.dashboard)  # index 0 = animated dashboard
        if explorer_panel:
            self.stack.addWidget(explorer_panel)  # index 1
        if settings_panel:
            self.stack.addWidget(settings_panel)  # index 2
        if about_panel:
            self.stack.addWidget(about_panel)  # index 3
        if devices_panel:
            self.stack.addWidget(devices_panel)  # index 4
        if network_panel:
            self.stack.addWidget(network_panel)  # index 5
        middle.addWidget(self.stack, stretch=1)
        self._start_pages = {
            "HOME": self.dashboard,
            "FILE MANAGER": explorer_panel,
            "DEVICES": devices_panel,
            "NETWORK OPTIONS": network_panel,
            "SETTINGS": settings_panel,
        }
        host_layout.addLayout(middle, stretch=1)

        # Bottom bar
        self.bottom_bar = BottomBar()
        self.bottom_bar.power_armed.connect(self._on_power_armed)
        self.bottom_bar.power_confirmed.connect(self._on_power_clicked)
        self.bottom_bar.bind_viewmodel(self.viewmodel)
        host_layout.addWidget(self.bottom_bar)

        self.setCentralWidget(host)

        # UI scaling
        self.setMinimumSize(
            round(DESIGN_WIDTH * UI_SCALE_MIN), round(DESIGN_HEIGHT * UI_SCALE_MIN)
        )
        self.ui_scaler = UiScaler(self)
        # Red alert: flash and sound the alarm when the condition turns red
        self.viewmodel.condition_changed.connect(self._on_condition_changed)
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
        # Saved settings: apply now, and again whenever one changes
        for key in (OPERATOR_NAME, CLOCK_24H, REDUCE_MOTION):
            self._on_setting_changed(key)
        self.settings.changed.connect(self._on_setting_changed)
        self._show_start_page()
        # Telemetry
        self.latest_telemetry: TelemetrySnapshot | None = None
        self.telemetry_mailbox = LatestSnapshotMailbox()
        self.telemetry_collector = TieredPsutilCollector(self.telemetry_mailbox)
        self.telemetry_collector.start()

        self._telemetry_timer = QTimer(self)
        self._telemetry_timer.setInterval(500)
        self._telemetry_timer.timeout.connect(self._drain_telemetry)
        self._telemetry_timer.start()

    def _on_setting_changed(self, key: str) -> None:
        """Apply one saved setting to the shell.

        Args:
            key: The AppSettings key that changed.
        """
        if key == OPERATOR_NAME:
            self.status_header.set_operator_label(str(self.settings.get(key)))
        elif key in (CLOCK_24H, SHOW_SECONDS):
            self.status_header.set_clock_format(
                clock_format(
                    bool(self.settings.get(CLOCK_24H)),
                    bool(self.settings.get(SHOW_SECONDS)),
                )
            )
        elif key == REDUCE_MOTION:
            self.dashboard.set_motion_enabled(not self.settings.get(key))
        elif key == START_FULLSCREEN and self.isVisible():
            if self.settings.get(key):
                self.showFullScreen()
            else:
                self.showNormal()

    def _show_start_page(self) -> None:
        """Open the page chosen as START PAGE in Settings."""
        page = self._start_pages.get(str(self.settings.get(START_PAGE)))
        if page is not None:
            self.stack.setCurrentWidget(page)

    def _drain_telemetry(self) -> None:
        """Keep the newest collector snapshot for pages that need it.

        The header readouts come from TelemetryViewModel alone, so each label
        has exactly one source.
        """
        snapshot = self.telemetry_mailbox.consume()
        if snapshot is not None:
            self.latest_telemetry = snapshot
            self.telemetry_updated.emit(snapshot)

    def _on_condition_changed(self, level: str) -> None:
        """Trigger the red-alert flash when the ship condition becomes RED.

        Args:
            level: New condition level.
        """
        if level == "RED":
            self._flash_red()

    def _flash_red(self):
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
        print("POWER pressed - shutting down")
        self.close()

    def _on_power_armed(self) -> None:
        """Play a warning tone while POWER waits for confirmation."""
        if self.audio is not None:
            self.audio.play("alert")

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
        if self.devices_panel is not None:
            self.stack.setCurrentWidget(self.devices_panel)

    def _on_network_clicked(self):
        if self.audio is not None:
            self.audio.play("space-coin")
        if self.network_panel is not None:
            self.stack.setCurrentWidget(self.network_panel)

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

    def closeEvent(self, event):  # noqa: N802
        """Handle window close event and stop telemetry collection."""
        if hasattr(self, "telemetry_collector"):
            self.telemetry_collector.stop()
        super().closeEvent(event)
