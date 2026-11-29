"""Audio playback engine (QSoundEffect)."""

from pathlib import Path
from typing import Dict

from PySide6.QtCore import QObject, QUrl
from PySide6.QtMultimedia import QSoundEffect


class AudioEngine(QObject):
    """Simple sound manager."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._effects: Dict[str, QSoundEffect] = {}
        self._sounds_dir = Path(__file__).resolve().parents[3] / "assets" / "sounds"

    def load(self, name: str, filename: str, volume: float = 0.65) -> None:
        path = self._sounds_dir / filename
        if not path.exists():
            print(f"[AudioEngine] Warning: sound file not found -> {path}")
            return

        effect = QSoundEffect(self)
        effect.setSource(QUrl.fromLocalFile(str(path)))
        effect.setVolume(max(0.0, min(1.0, volume)))
        effect.setLoopCount(1)
        self._effects[name] = effect

    def play(self, name: str) -> None:
        effect = self._effects.get(name)
        if effect is not None:
            effect.stop()
            effect.play()
        else:
            print(f"[AudioEngine] Sound '{name}' is not loaded")

    def stop(self, name: str) -> None:
        effect = self._effects.get(name)
        if effect is not None:
            effect.stop()

    def set_volume(self, name: str, volume: float) -> None:
        effect = self._effects.get(name)
        if effect is not None:
            effect.setVolume(max(0.0, min(1.0, volume)))

    def is_loaded(self, name: str) -> bool:
        return name in self._effects

# This was built by referencing the following Qt documentation:
# QMediaPlayer, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtMultimedia/QMediaPlayer.html
# QAudioOutput, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtMultimedia/QAudioOutput.html
# QMediaDevices, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtMultimedia/QMediaDevices.html
