"""Proportional UI scaling so the whole LCARS interface grows with the window.

Every size in the code base is written for a DESIGN_WIDTH x DESIGN_HEIGHT
window. UiScaler watches the main window, works out a scale factor, and then
multiplies, for every widget inside it:

* ``font-size`` values in its stylesheet (px or pt),
* fixed heights and widths (set with setFixedHeight / setFixedWidth),
* fonts set directly with setFont,
* the application's default font, used by everything else.

Widgets need no changes. If a widget replaces its own stylesheet later (for
example a readout that recolors itself), the new stylesheet becomes its base
and is scaled again automatically.
"""

from PySide6.QtCore import QEvent, QObject, Qt, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QWidget

from lcars_gui_app.views.layout_tokens import (
    FONT_SIZE_FLOOR,
    UI_SCALE_STEP,
    compute_ui_scale,
    scale_px,
    scale_stylesheet,
)

QWIDGETSIZE_MAX = 16777215
RESIZE_DEBOUNCE_MS = 30

# Per-widget dynamic properties remembering design-size values
_BASE_QSS = "lcarsBaseQss"
_APPLIED_QSS = "lcarsAppliedQss"
_BASE_FONT = "lcarsBaseFont"
_APPLIED_FONT = "lcarsAppliedFont"
_AXES = {
    "h": ("lcarsBaseFixedH", "lcarsAppliedFixedH"),
    "w": ("lcarsBaseFixedW", "lcarsAppliedFixedW"),
}

_RESTYLE_EVENTS = (QEvent.Type.StyleChange, QEvent.Type.Polish)


class UiScaler(QObject):
    """Scale fonts and fixed sizes of a window's widgets with the window size.

    Attributes:
        scale_changed: Emitted with the new scale factor after it is applied.
    """

    scale_changed = Signal(float)

    def __init__(self, root: QWidget) -> None:
        """Start watching root and every widget inside it.

        Args:
            root: Top-level window whose size drives the scale.
        """
        super().__init__(root)
        self._root = root
        self._scale = 1.0
        self._pending: set[QWidget] = set()

        app = QApplication.instance()
        self._base_app_point_size = app.font().pointSizeF()

        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(RESIZE_DEBOUNCE_MS)
        self._resize_timer.timeout.connect(self._update_scale)

        self._flush_timer = QTimer(self)
        self._flush_timer.setSingleShot(True)
        self._flush_timer.setInterval(0)
        self._flush_timer.timeout.connect(self._flush_pending)

        # App-wide filter: catches restyles and newly shown widgets too
        app.installEventFilter(self)

    @property
    def scale(self) -> float:
        """Return the scale factor currently applied."""
        return self._scale

    def eventFilter(  # noqa: N802 - Qt override
        self, watched: QObject, event: QEvent
    ) -> bool:
        """React to window resizes and to widgets changing their stylesheet.

        Args:
            watched: Object the event was sent to.
            event: The event being delivered.

        Returns:
            Always False so the event continues to its target.
        """
        event_type = event.type()
        if event_type == QEvent.Type.Resize and watched is self._root:
            self._resize_timer.start()
        elif (
            event_type in _RESTYLE_EVENTS
            and self._scale != 1.0
            and isinstance(watched, QWidget)
            and self._root.isAncestorOf(watched)
        ):
            # Defer: changing a stylesheet inside its own StyleChange is unsafe
            self._pending.add(watched)
            self._flush_timer.start()
        return False

    def _update_scale(self) -> None:
        """Recompute the scale from the window size and apply it if changed."""
        new_scale = compute_ui_scale(self._root.width(), self._root.height())
        if abs(new_scale - self._scale) < UI_SCALE_STEP:
            return
        self._scale = new_scale
        self._apply_to_all()
        self.scale_changed.emit(new_scale)

    def _apply_to_all(self) -> None:
        """Scale the application font and every widget inside the window."""
        if self._base_app_point_size > 0:  # -1 when the app font uses pixels
            app_font = QApplication.font()
            app_font.setPointSizeF(self._base_app_point_size * self._scale)
            QApplication.setFont(app_font)

        for widget in [self._root, *self._root.findChildren(QWidget)]:
            self._scale_widget(widget)

    def _flush_pending(self) -> None:
        """Scale widgets that restyled themselves since the last flush."""
        pending, self._pending = self._pending, set()
        for widget in pending:
            try:
                self._scale_widget(widget)
            except RuntimeError:
                continue  # widget was deleted before the flush

    def _scale_widget(self, widget: QWidget) -> None:
        """Apply the current scale to one widget.

        Args:
            widget: Widget to scale.
        """
        has_qss_font = self._scale_stylesheet(widget)
        if widget is self._root or widget.objectName().startswith("qt_"):
            return  # leave Qt's own internal helper widgets alone
        self._scale_fixed_size(widget, "h")
        self._scale_fixed_size(widget, "w")
        if not has_qss_font:
            self._scale_explicit_font(widget)

    def _scale_stylesheet(self, widget: QWidget) -> bool:
        """Scale font sizes in the widget's own stylesheet.

        Args:
            widget: Widget whose stylesheet to scale.

        Returns:
            True if the stylesheet sets a font size.
        """
        current = widget.styleSheet()
        if current != widget.property(_APPLIED_QSS):
            # Set or replaced by the widget's own code: that is the new base
            widget.setProperty(_BASE_QSS, current)
        base = widget.property(_BASE_QSS) or ""
        if "font-size" not in base:
            widget.setProperty(_APPLIED_QSS, current)
            return False

        scaled = scale_stylesheet(base, self._scale)
        widget.setProperty(_APPLIED_QSS, scaled)
        if scaled != current:
            widget.setStyleSheet(scaled)
        return True

    def _scale_fixed_size(self, widget: QWidget, axis: str) -> None:
        """Scale a fixed height or width, if the widget has one.

        Args:
            widget: Widget to scale.
            axis: "h" for height or "w" for width.
        """
        if axis == "h":
            low, high = widget.minimumHeight(), widget.maximumHeight()
        else:
            low, high = widget.minimumWidth(), widget.maximumWidth()
        if low != high or not 0 < low < QWIDGETSIZE_MAX:
            return

        base_key, applied_key = _AXES[axis]
        if low != widget.property(applied_key):
            widget.setProperty(base_key, low)
        target = scale_px(int(widget.property(base_key)), self._scale)
        widget.setProperty(applied_key, target)
        if target != low:
            if axis == "h":
                widget.setFixedHeight(target)
            else:
                widget.setFixedWidth(target)

    def _scale_explicit_font(self, widget: QWidget) -> None:
        """Scale a font the widget set with setFont.

        Args:
            widget: Widget to scale.
        """
        if not widget.testAttribute(Qt.WidgetAttribute.WA_SetFont):
            return
        font = widget.font()
        uses_pixels = font.pixelSize() > 0
        current = float(font.pixelSize() if uses_pixels else font.pointSizeF())
        if current != widget.property(_APPLIED_FONT):
            widget.setProperty(_BASE_FONT, current)
        base = float(widget.property(_BASE_FONT))

        scaled_font = QFont(font)
        if uses_pixels:
            target = float(scale_px(round(base), self._scale, FONT_SIZE_FLOOR))
            scaled_font.setPixelSize(int(target))
        else:
            target = max(float(FONT_SIZE_FLOOR), base * self._scale)
            scaled_font.setPointSizeF(target)
        widget.setProperty(_APPLIED_FONT, target)
        if target != current:
            widget.setFont(scaled_font)


# This was built by referencing the following Qt documentation:
# QObject.eventFilter, find it here:
# https://doc.qt.io/qtforpython-6/PySide6/QtCore/QObject.html
# Qt Style Sheets reference (font-size), find it here:
# https://doc.qt.io/qt-6/stylesheet-reference.html
