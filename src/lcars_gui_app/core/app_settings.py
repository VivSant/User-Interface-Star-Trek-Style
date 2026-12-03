"""Saved user settings, shared by the Settings page and the main window.

Values are stored with QSettings, which on Linux writes a small text file in
~/.config, so choices survive restarts.
"""

from PySide6.QtCore import QObject, QSettings, Signal

ORGANIZATION = "LCARS"
APPLICATION = "LCARS Interface"

# Setting keys ("section/name");
OPERATOR_NAME = "shell/operator_name"
START_PAGE = "shell/start_page"
START_FULLSCREEN = "display/start_fullscreen"
REDUCE_MOTION = "display/reduce_motion"
CLOCK_24H = "time/clock_24h"
SHOW_SECONDS = "time/show_seconds"
SOUND_ENABLED = "sound/enabled"
SOUND_VOLUME = "sound/volume"

START_PAGES = ("HOME", "FILE MANAGER", "DEVICES", "NETWORK OPTIONS", "SETTINGS")

DEFAULTS: dict[str, object] = {
    OPERATOR_NAME: "Star Commander Morris",
    START_PAGE: "HOME",
    START_FULLSCREEN: False,
    REDUCE_MOTION: False,
    CLOCK_24H: True,
    SHOW_SECONDS: True,
    SOUND_ENABLED: True,
    SOUND_VOLUME: 1.0,
}


def clock_format(use_24h: bool, show_seconds: bool) -> str:
    """Return the Qt time format for the top-bar clock.

    Args:
        use_24h: True for 24-hour time, False for 12-hour with AM/PM.
        show_seconds: Whether to include seconds.

    Returns:
        A QTime format string such as "HH:mm:ss" or "h:mm AP".
    """
    seconds = ":ss" if show_seconds else ""
    return f"HH:mm{seconds}" if use_24h else f"h:mm{seconds} AP"


class AppSettings(QObject):
    """Typed access to saved settings, with a signal when one changes.

    Attributes:
        changed: Emitted with the key of a setting whose value changed.
    """

    changed = Signal(str)

    def __init__(
        self, store: QSettings | None = None, parent: QObject | None = None
    ) -> None:
        """Open the settings store.

        Args:
            store: QSettings to use; tests pass one backed by a temporary file.
            parent: Optional Qt parent object.
        """
        super().__init__(parent)
        self._store = store or QSettings(ORGANIZATION, APPLICATION)

    def get(self, key: str) -> object:
        """Return a setting's saved value, or its default.

        Args:
            key: One of the key constants in this module.

        Returns:
            The value, converted to the same type as the default.
        """
        default = DEFAULTS[key]
        return self._store.value(key, default, type=type(default))

    def set(self, key: str, value: object) -> None:
        """Save a setting and emit changed if the value is different.

        Args:
            key: One of the key constants in this module.
            value: New value, of the same type as the default.
        """
        if self.get(key) == value:
            return
        self._store.setValue(key, value)
        self._store.sync()  # write to disk now, not only on exit
        self.changed.emit(key)


# This was built by referencing the following Qt documentation:
# QSettings, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtCore/QSettings.html
