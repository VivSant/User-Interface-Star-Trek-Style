"""Tests for the volume slider curve."""

import pytest

from lcars_gui_app.core.audio_engine import slider_to_gain


def test_slider_curve() -> None:
    """Silent at 0, full at 1, half slider well below half gain, clamped."""
    assert slider_to_gain(0.0) == 0.0
    assert slider_to_gain(1.0) == 1.0
    assert slider_to_gain(0.5) == pytest.approx(0.125)
    assert slider_to_gain(-1.0) == 0.0
    assert slider_to_gain(2.0) == 1.0
