"""About panel with team credits and version info."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class AboutPanel(QWidget):
    """LCARS about panel with team credits and version info."""

    def __init__(self, parent=None):
        """Initialize the about panel with team credits and version info."""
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
            "Team Lead — Samuel George\n"
            "Business Analyst — Cayne Clark\n"
            "Programming Lead — Isaac Breen\n"
            "Configuration manager — Vivian Santiago\n"
            "Test Engineer — Alexandria Smith\n"
            "Documentation — Jackie Perdomo\n\n"
            "Built with PySide6"
        )
        credits.setStyleSheet("color: #E8E8F0; font-size: 16px;")
        credits.setAlignment(Qt.AlignmentFlag.AlignCenter)
        credits.setWordWrap(True)
        layout.addWidget(credits)

        layout.addStretch()
