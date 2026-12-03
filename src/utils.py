"""Small text helpers shared across the pipeline."""

from __future__ import annotations


def truncate_diff(diff: str, max_chars: int) -> str:
    """Keep the head and tail of a large diff so prompts stay within budget."""

    if max_chars <= 0 or len(diff) <= max_chars:
        return diff
    head = max_chars // 2
    tail = max_chars - head
    omitted = len(diff) - max_chars
    return (
        diff[:head] + f"\n... [diff truncated: {omitted} characters omitted] ...\n" + diff[-tail:]
    )
