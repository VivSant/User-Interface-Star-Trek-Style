"""Simple placeholder panel for navigation."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class SimplePanel(QWidget):
    """Simple placeholder panel for navigation."""

    def __init__(self, title: str, parent=None):
        """Initialize the simple panel with a title label."""
        super().__init__(parent)
        layout = QVBoxLayout(self)
        label = QLabel(title)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("color: #FF9900; font-size: 28px; font-weight: bold;")
        layout.addWidget(label)


# This was built by referencing PySide6 QLabel, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QLabel.html
