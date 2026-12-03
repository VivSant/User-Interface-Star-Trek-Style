"""Tests for saved settings and the clock format helper."""

from PySide6.QtCore import QSettings

from lcars_gui_app.core.app_settings import (
    CLOCK_24H,
    DEFAULTS,
    OPERATOR_NAME,
    SOUND_VOLUME,
    AppSettings,
    clock_format,
)


def _settings(tmp_path) -> AppSettings:
    """AppSettings backed by a temporary file instead of ~/.config."""
    store = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    return AppSettings(store)


def test_clock_format_variants() -> None:
    """24/12-hour and seconds on/off map to the right Qt formats."""
    assert clock_format(True, True) == "HH:mm:ss"
    assert clock_format(True, False) == "HH:mm"
    assert clock_format(False, True) == "h:mm:ss AP"
    assert clock_format(False, False) == "h:mm AP"


def test_unsaved_settings_use_defaults(tmp_path) -> None:
    """A fresh settings file returns every default."""
    settings = _settings(tmp_path)
    for key, default in DEFAULTS.items():
        assert settings.get(key) == default


def test_values_survive_a_restart(tmp_path) -> None:
    """A second AppSettings on the same file sees saved values, with types."""
    _settings(tmp_path).set(CLOCK_24H, False)
    _settings(tmp_path).set(SOUND_VOLUME, 0.4)

    reopened = _settings(tmp_path)
    assert reopened.get(CLOCK_24H) is False
    assert reopened.get(SOUND_VOLUME) == 0.4


def test_changed_fires_only_for_real_changes(tmp_path) -> None:
    """Setting the same value again does not emit changed."""
    settings = _settings(tmp_path)
    seen: list[str] = []
    settings.changed.connect(seen.append)

    settings.set(OPERATOR_NAME, "Captain Picard")
    settings.set(OPERATOR_NAME, "Captain Picard")

    assert seen == [OPERATOR_NAME]
