"""Boot sequence for the LCARS UI."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QObject, QTimer, Signal

if TYPE_CHECKING:
    from lcars_gui_app.core.audio_engine import AudioEngine

BOOT_SOUND_NAME = "boot_1"

DEFAULT_BOOT_STEPS: tuple[tuple[str, int], ...] = (
    ("INITIALIZING LCARS INTERFACE", 900),
    ("LOADING CORE SYSTEMS", 700),
    ("NETWORK SUBSYSTEM ONLINE", 800),
    ("AUDIO MATRIX READY", 600),
    ("ALL SYSTEMS NOMINAL", 1000),
)


class BootSequence(QObject):
    """Timed series of boot status messages with an optional boot sound.

    Each step emits its message, plays the boot sound, then waits for the
    step's delay before moving on. After the last step's delay, ``finished``
    is emitted once.

    Attributes:
        message_changed: Emitted with the status text of each boot step.
        finished: Emitted once after the final step's delay has elapsed.
    """

    message_changed = Signal(str)
    finished = Signal()

    def __init__(
        self,
        audio_engine: AudioEngine | None = None,
        steps: tuple[tuple[str, int], ...] = DEFAULT_BOOT_STEPS,
        parent: QObject | None = None,
    ) -> None:
        """Initialize the boot sequence.

        Args:
            audio_engine: Optional engine used to play the boot sound.
            steps: (message, delay in milliseconds) pairs shown in order.
            parent: Optional Qt parent object.
        """
        super().__init__(parent)
        self.audio = audio_engine
        self.steps = steps

        self._index = 0
        self._running = False
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._next)

    @property
    def is_running(self) -> bool:
        """Return whether the sequence is currently in progress."""
        return self._running

    def start(self) -> None:
        """Begin the boot sequence from the first step.

        Calling this while a sequence is already running restarts it.
        """
        self._timer.stop()
        self._index = 0
        self._running = True
        self._next()

    def stop(self) -> None:
        """Cancel the sequence without emitting ``finished``."""
        self._timer.stop()
        self._running = False

    def _next(self) -> None:
        """Emit the current step and schedule the following one."""
        if not self._running:
            return

        if self._index >= len(self.steps):
            self._running = False
            self.finished.emit()
            return

        message, delay_ms = self.steps[self._index]
        self.message_changed.emit(message)

        if self.audio is not None:
            self.audio.play(BOOT_SOUND_NAME)

        self._index += 1
        self._timer.start(delay_ms)


# This was built by referencing PySide6 QTimer, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtCore/QTimer.html
