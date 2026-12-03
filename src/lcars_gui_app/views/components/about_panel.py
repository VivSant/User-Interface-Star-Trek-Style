"""About page with version info and team credits."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from lcars_gui_app import __version__
from lcars_gui_app.views.layout_tokens import LCARS_AMBER, LCARS_GOLD, LCARS_LAVENDER

TEAM = (
    ("TEAM LEAD", "Samuel George"),
    ("BUSINESS ANALYST", "Cayne Clark"),
    ("PROGRAMMING LEAD", "Isaac Breen"),
    ("CONFIGURATION MANAGER", "Vivian Santiago"),
    ("TEST ENGINEER", "Alexandria Smith"),
    ("DOCUMENTATION", "Jackie Perdomo"),
)


class AboutPanel(QWidget):
    """Version and credits, centered and sized to fill the page."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Build the page.

        Args:
            parent: Optional parent widget.
        """
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(18)
        layout.addStretch(1)  # equal stretch above and below centers vertically

        layout.addWidget(
            self._label("LCARS INTERFACE", LCARS_AMBER, 48, bold=True),
        )
        layout.addWidget(
            self._label(f"VERSION {__version__}", LCARS_GOLD, 26, bold=True),
        )
        layout.addSpacing(24)
        layout.addWidget(self._label("TEAM CREDITS", LCARS_AMBER, 30, bold=True))

        # Two-column table: roles right-aligned, names left-aligned, so the
        # names line up down the middle of the page
        credits = QGridLayout()
        credits.setHorizontalSpacing(28)
        credits.setVerticalSpacing(10)
        for row, (role, name) in enumerate(TEAM):
            role_label = self._label(role, LCARS_LAVENDER, 24, bold=True)
            role_label.setAlignment(Qt.AlignmentFlag.AlignRight)
            name_label = self._label(name, "#E8E8F0", 24)
            name_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
            credits.addWidget(role_label, row, 0)
            credits.addWidget(name_label, row, 1)

        centered = QHBoxLayout()
        centered.addStretch(1)
        centered.addLayout(credits)
        centered.addStretch(1)
        layout.addLayout(centered)

        layout.addSpacing(24)
        layout.addWidget(self._label("BUILT WITH PYSIDE6", LCARS_GOLD, 20))
        layout.addStretch(1)

    @staticmethod
    def _label(text: str, color: str, size_px: int, bold: bool = False) -> QLabel:
        """Create a centered label.

        Args:
            text: Label text.
            color: Text color.
            size_px: Font size in pixels at the design window size.
            bold: Whether to use bold text.

        Returns:
            The styled label.
        """
        label = QLabel(text)
        weight = " font-weight: bold;" if bold else ""
        label.setStyleSheet(f"color: {color}; font-size: {size_px}px;{weight}")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return label
