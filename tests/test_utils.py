from __future__ import annotations

from src.utils import truncate_diff


def test_truncate_keeps_small_diff_untouched() -> None:
    diff = "+short"
    assert truncate_diff(diff, 100) == diff


def test_truncate_large_diff_keeps_head_and_tail() -> None:
    diff = "A" * 1000 + "B" * 1000
    result = truncate_diff(diff, 200)
    assert len(result) < len(diff)
    assert result.startswith("A" * 100)
    assert result.endswith("B" * 100)
    assert "truncated" in result


def test_truncate_disabled_with_zero() -> None:
    diff = "x" * 500
    assert truncate_diff(diff, 0) == diff
