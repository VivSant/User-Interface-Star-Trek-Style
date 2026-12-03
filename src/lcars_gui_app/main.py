"""Entry point for the LCARS GUI application."""

import sys

from PySide6.QtWidgets import QApplication

from lcars_gui_app.core.app_settings import START_FULLSCREEN, AppSettings
from lcars_gui_app.core.audio_engine import AudioEngine
from lcars_gui_app.viewmodels.telemetry_vm import TelemetryViewModel
from lcars_gui_app.views.components.about_panel import AboutPanel
from lcars_gui_app.views.components.devices_panel import DevicesPanel
from lcars_gui_app.views.components.file_explorer import FileExplorerPanel
from lcars_gui_app.views.components.network_panel import NetworkPanel
from lcars_gui_app.views.components.settings_panel import SettingsPanel
from lcars_gui_app.views.layout_tokens import LCARS_QSS
from lcars_gui_app.views.main_window import LcarsMainWindow
from lcars_gui_app.views.panel_container import LcarsPanelContainer
from lcars_gui_app.views.panel_grid import LcarsPanelGrid


def main() -> int:
    """Create and run the LCARS GUI application.

    Returns:
        Application exit status code.
    """
    app = QApplication(sys.argv)
    app.setStyleSheet(LCARS_QSS)

    # Audio engine
    audio = AudioEngine()
    audio.load("click", "click.wav")
    audio.load("boot_1", "boot_1.wav")
    audio.load("power", "power.wav")
    audio.load("alert", "alert.wav")
    audio.load("space-coin", "space-coin.wav")
    settings = AppSettings()
    viewmodel = TelemetryViewModel()
    panel_grid = LcarsPanelGrid()

    explorer_panel = LcarsPanelContainer("FILE EXPLORER", panel_grid)
    explorer_panel.add_body_widget(FileExplorerPanel())

    settings_panel = LcarsPanelContainer("SYSTEM SETTINGS", panel_grid)
    settings_panel.add_body_widget(SettingsPanel(audio_engine=audio, settings=settings))

    about_panel = LcarsPanelContainer("ABOUT", panel_grid)
    about_panel.add_body_widget(AboutPanel(), stretch=1)

    devices_view = DevicesPanel()
    devices_panel = LcarsPanelContainer("DEVICES", panel_grid)
    devices_panel.add_body_widget(devices_view)

    network_view = NetworkPanel()
    network_panel = LcarsPanelContainer("NETWORK OPTIONS", panel_grid)
    network_panel.add_body_widget(network_view)

    window = LcarsMainWindow(
        viewmodel,
        panel_grid=panel_grid,
        audio_engine=audio,
        explorer_panel=explorer_panel,
        settings_panel=settings_panel,
        about_panel=about_panel,
        devices_panel=devices_panel,
        network_panel=network_panel,
        settings=settings,
    )
    if AppSettings().get(START_FULLSCREEN):
        window.showFullScreen()
    else:
        window.show()
    window.telemetry_updated.connect(devices_view.update_snapshot)
    window.telemetry_updated.connect(network_view.update_snapshot)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
