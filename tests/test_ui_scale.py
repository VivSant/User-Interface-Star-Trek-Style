"""Tests for the UI scaling helpers in layout_tokens."""

import pytest

from lcars_gui_app.views.layout_tokens import (
    DESIGN_HEIGHT,
    DESIGN_WIDTH,
    UI_SCALE_MAX,
    UI_SCALE_MIN,
    compute_ui_scale,
    scale_stylesheet,
)


def test_scale_follows_the_smaller_ratio_and_is_clamped() -> None:
    """Design size is 1.0, 1080p is 1.5, and extremes are clamped."""
    assert compute_ui_scale(DESIGN_WIDTH, DESIGN_HEIGHT) == 1.0
    assert compute_ui_scale(1920, 1080) == pytest.approx(1.5)
    assert compute_ui_scale(100, 100) == UI_SCALE_MIN
    assert compute_ui_scale(10_000, 10_000) == UI_SCALE_MAX


def test_scale_stylesheet_only_changes_font_sizes() -> None:
    """Font sizes scale; padding, borders and colors are untouched."""
    qss = "color: #FF9900; font-size: 18px; padding: 2px 0; border: 2px;"
    assert scale_stylesheet(qss, 2.0) == (
        "color: #FF9900; font-size: 36px; padding: 2px 0; border: 2px;"
    )
