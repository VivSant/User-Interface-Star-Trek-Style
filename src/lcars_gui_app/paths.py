"""Locations of files bundled inside the lcars_gui_app package.

Assets live inside the package (src/lcars_gui_app/assets) so they travel with
the code: when running from the source folder, after ``pip install``, and in
frozen builds (pyside6-deploy/Nuitka, PyInstaller) that copy the package's
data files next to its modules.
"""

from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = PACKAGE_DIR / "assets"
SOUNDS_DIR = ASSETS_DIR / "sounds"


def asset_path(*parts: str) -> Path:
    """Return the absolute path to a file inside the assets folder.

    Args:
        *parts: Path segments below assets/, e.g. ("sounds", "power.wav").

    Returns:
        Absolute path to the asset (it is not checked for existence).
    """
    return ASSETS_DIR.joinpath(*parts)
