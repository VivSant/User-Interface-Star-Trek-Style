"""Tests that every sound the app loads ships inside the package."""

import re

from lcars_gui_app.paths import PACKAGE_DIR, SOUNDS_DIR

_LOAD_CALL = re.compile(r"""\.load\(\s*["'][^"']+["']\s*,\s*["']([^"']+)["']""")


def test_every_loaded_sound_exists() -> None:
    """Each file passed to audio.load(...) is in lcars_gui_app/assets/sounds."""
    loaded = {
        match.group(1)
        for source in PACKAGE_DIR.rglob("*.py")
        for match in _LOAD_CALL.finditer(source.read_text(encoding="utf-8"))
    }
    assert loaded
    missing = sorted(name for name in loaded if not (SOUNDS_DIR / name).is_file())
    assert not missing, f"missing sound files: {missing}"
