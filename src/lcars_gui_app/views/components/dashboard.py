"""Animated home dashboard with radar and telemetry graph."""

import math

from PySide6.QtCore import QPointF, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget


class RadarWidget(QWidget):
    """Animated radar widget with rotating sweep and concentric circles."""

    def __init__(self, parent=None):
        """Initialize the radar widget with a rotating sweep and concentric circles."""
        super().__init__(parent)
        self.setMinimumSize(180, 180)
        self._angle = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(50)

    def set_animating(self, animating: bool) -> None:
        """Start or pause the sweep animation.

        Args:
            animating: True to animate, False to freeze.
        """
        if animating:
            self._timer.start(50)
        else:
            self._timer.stop()

    def _tick(self):
        self._angle = (self._angle + 4) % 360
        self.update()

    def paintEvent(self, event):  # noqa: N802
        """Paint the radar widget with concentric circles and a rotating sweep."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        center = self.rect().center()
        radius = min(self.width(), self.height()) // 2 - 10

        # Circles
        painter.setPen(QPen(QColor("#FF9900"), 1))
        for r in (radius, radius * 0.66, radius * 0.33):
            painter.drawEllipse(center, r, r)

        # Sweep
        painter.setPen(QPen(QColor("#FFCC00"), 2))
        rad = math.radians(self._angle)
        end = QPointF(
            center.x() + radius * math.cos(rad), center.y() + radius * math.sin(rad)
        )
        painter.drawLine(center, end)


class GraphWidget(QWidget):
    """Animated graph widget with random telemetry data."""

    def __init__(self, parent=None):
        """Initialize the graph widget with random telemetry data."""
        super().__init__(parent)
        self.setMinimumHeight(180)
        self._points = [50] * 40
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(200)

    def set_animating(self, animating: bool) -> None:
        """Start or pause the sweep animation.

        Args:
            animating: True to animate, False to freeze.
        """
        if animating:
            self._timer.start(200)
        else:
            self._timer.stop()

    def _tick(self):
        self._points.pop(0)
        import random

        self._points.append(random.randint(20, 90))
        self.update()

    def paintEvent(self, event):  # noqa: N802
        """Paint the graph widget with a line graph of telemetry data."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#000000"))

        w = self.width()
        h = self.height()
        step = w / max(1, len(self._points) - 1)

        painter.setPen(QPen(QColor("#FF9900"), 2))
        for i in range(1, len(self._points)):
            x1 = (i - 1) * step
            y1 = h - (self._points[i - 1] / 100) * h
            x2 = i * step
            y2 = h - (self._points[i] / 100) * h
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))


class Dashboard(QWidget):
    """Animated home dashboard with radar and telemetry graph."""

    def __init__(self, parent=None):
        """Initialize the dashboard with radar and telemetry graph."""
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)

        # Left panel
        left = QFrame()
        left.setStyleSheet(
            "background: #111; border: 2px solid #FF9900; border-radius: 12px;"
        )
        left_layout = QVBoxLayout(left)
        left_layout.addWidget(QLabel("VESSEL / SYSTEM STATUS"))
        self._radar = RadarWidget()
        left_layout.addWidget(self._radar)
        left_layout.addStretch()

        # Right panel
        right = QFrame()
        right.setStyleSheet(
            "background: #111; border: 2px solid #FF9900; border-radius: 12px;"
        )
        right_layout = QVBoxLayout(right)
        right_layout.addWidget(QLabel("FLIGHT TELEMETRY"))
        self._graph = GraphWidget()
        right_layout.addWidget(self._graph)
        right_layout.addStretch()

        layout.addWidget(left, 1)
        layout.addWidget(right, 1)

    def set_motion_enabled(self, enabled: bool) -> None:
        """Run or pause the radar and graph animations (reduce motion).

        Args:
            enabled: True to animate, False to freeze both.
        """
        self._radar.set_animating(enabled)
        self._graph.set_animating(enabled)
