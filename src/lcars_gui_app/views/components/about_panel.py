"""About panel with team credits and version info."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class AboutPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(16)

        title = QLabel("ABOUT")
        title.setStyleSheet("color: #FF9900; font-size: 28px; font-weight: bold;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        version = QLabel("LCARS Interface\nVersion 0.1.0")
        version.setStyleSheet("color: #FFCC99; font-size: 18px; font-weight: bold;")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version)

        credits = QLabel(
            "Team Credits\n\n"
            "VivSant — Lead Developer\n"
            "Team Member 2 — UI / Layout\n"
            "Team Member 3 — Telemetry\n"
            "Team Member 4 — Audio & Settings\n\n"
            "Built with PySide6"
        )
        credits.setStyleSheet("color: #E8E8F0; font-size: 16px;")
        credits.setAlignment(Qt.AlignmentFlag.AlignCenter)
        credits.setWordWrap(True)
        layout.addWidget(credits)

        layout.addStretch()