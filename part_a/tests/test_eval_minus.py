"""Regression: RoCktNet key_specs strings use the typographic minus (U+2212); it must parse as negative."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parta import evaluate_v2 as e  # noqa: E402


def test_unicode_minus_in_rocktnet_strings():
    assert e.pool_from_strings(["−75 dB"]) == e.pool_from_strings(["-75 dB"])
    assert e.pool_from_strings(["−75 dB"]) != e.pool_from_strings(["75 dB"])
