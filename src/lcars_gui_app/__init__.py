"""LCARS GUI App."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("lcars-gui-app")
except PackageNotFoundError:  # running from source without `pip install -e .`
    __version__ = "dev"
