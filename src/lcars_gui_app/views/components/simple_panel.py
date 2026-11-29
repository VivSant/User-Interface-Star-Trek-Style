"""Simple placeholder panel for navigation."""

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget
from PySide6.QtCore import Qt


class SimplePanel(QWidget):
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        label = QLabel(title)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("color: #FF9900; font-size: 28px; font-weight: bold;")
        layout.addWidget(label)

# This was built by referencing PySide6 QLabel, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QLabel.html