"""Shared LCARS building blocks for pages split into browsable sections."""

from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from lcars_gui_app.views.formatting import usage_level
from lcars_gui_app.views.layout_tokens import LCARS_AMBER, LCARS_GOLD, LCARS_LAVENDER

LEVEL_COLORS = {
    "normal": LCARS_AMBER,
    "warning": LCARS_GOLD,
    "critical": "#CC2222",
}
SECTION_BUTTON_QSS = f"""
    QPushButton {{
        background: {LCARS_LAVENDER};
        color: #000000;
        font-size: 14px;
        font-weight: bold;
        border: none;
        border-radius: 14px;
        padding: 6px 18px;
    }}
    QPushButton:hover:!checked {{
        background: {LCARS_GOLD};
    }}
    QPushButton:checked {{
        background: {LCARS_AMBER};
    }}
"""


class LcarsMeter(QWidget):
    """One LCARS readout row: name, usage bar and value text."""

    def __init__(self, name: str, parent: QWidget | None = None) -> None:
        """Build the row.

        Args:
            name: Text shown on the left, e.g. "/home" or "CORE 3".
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self._level: str | None = None

        self._name = QLabel(name)
        self._name.setMinimumWidth(90)
        self._name.setStyleSheet(
            f"color: {LCARS_LAVENDER}; font-size: 14px; font-weight: bold;"
        )

        self._bar = QProgressBar()
        self._bar.setRange(0, 1000)
        self._bar.setTextVisible(False)
        self._bar.setFixedHeight(14)

        self._value = QLabel("--")
        self._value.setStyleSheet(f"color: {LCARS_AMBER}; font-size: 14px;")

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 2, 0, 2)
        row.setSpacing(10)
        row.addWidget(self._name)
        row.addWidget(self._bar, stretch=1)
        row.addWidget(self._value)
        self._apply_level("normal")

    def set_reading(
        self, percent: float | None, text: str, invert_level: bool = False
    ) -> None:
        """Show a new reading.

        Args:
            percent: Fill from 0 to 100, or None if unknown.
            text: Value text shown on the right.
            invert_level: Color by how empty the bar is instead of how full,
                for readings where low is bad (battery, Wi-Fi signal).
        """
        self._bar.setValue(round((percent or 0.0) * 10))
        self._value.setText(text)
        if invert_level and percent is not None:
            self._apply_level(usage_level(100.0 - percent))
        else:
            self._apply_level(usage_level(percent))

    def _apply_level(self, level: str) -> None:
        """Recolor the bar, only when its level actually changes.

        Args:
            level: "normal", "warning" or "critical".
        """
        if level == self._level:
            return
        self._level = level
        self._bar.setStyleSheet(
            "QProgressBar { background: #222222; border: none;"
            " border-radius: 7px; }"
            f"QProgressBar::chunk {{ background: {LEVEL_COLORS[level]};"
            " border-radius: 7px; }"
        )


class SectionedPanel(QWidget):
    """A page with LCARS section buttons on top and one section shown below.

    Subclasses call add_section() for each section, fill the returned layout,
    then call finish_sections() once at the end of their __init__.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Create the empty button row and page stack.

        Args:
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self._page_layouts: list[QVBoxLayout] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        self._nav_row = QHBoxLayout()
        self._nav_row.setSpacing(8)
        self._section_buttons = QButtonGroup(self)
        self._section_buttons.setExclusive(True)
        self._pages = QStackedWidget()
        layout.addLayout(self._nav_row)
        layout.addWidget(self._pages, stretch=1)

    def add_section(self, title: str) -> QVBoxLayout:
        """Add a section button and its page.

        Args:
            title: Button text, e.g. "STORAGE".

        Returns:
            The page's layout, for the caller to fill.
        """
        index = self._pages.count()
        button = QPushButton(title)
        button.setCheckable(True)
        button.setStyleSheet(SECTION_BUTTON_QSS)
        self._section_buttons.addButton(button, index)
        self._nav_row.addWidget(button)

        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(6)
        self._pages.addWidget(page)
        self._page_layouts.append(page_layout)
        return page_layout

    def finish_sections(self) -> None:
        """Top-align every page, left-align the buttons, show the first section."""
        for page_layout in self._page_layouts:
            page_layout.addStretch()
        self._nav_row.addStretch()
        self._section_buttons.idClicked.connect(self._pages.setCurrentIndex)
        if self._page_layouts:
            self._section_buttons.button(0).setChecked(True)

    @staticmethod
    def info_label(text: str) -> QLabel:
        """Create a small gold info line.

        Args:
            text: Initial text.

        Returns:
            The styled label.
        """
        label = QLabel(text)
        label.setStyleSheet(f"color: {LCARS_GOLD}; font-size: 14px;")
        return label


# This was built by referencing the following Qt documentation:
# QProgressBar, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QProgressBar.html
# QButtonGroup (exclusive section buttons), find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QButtonGroup.html
# QStackedWidget, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QStackedWidget.html
