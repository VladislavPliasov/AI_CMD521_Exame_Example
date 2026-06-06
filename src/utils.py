"""Utility functions for formatting and display."""

from __future__ import annotations


def print_rows(headers: list[str], rows: list[tuple], max_width: int = 50) -> None:
    """Print rows in a formatted table."""
    if not rows:
        print("  (no rows)")
        return
    str_rows = []
    for row in rows:
        cells = []
        for v in row:
            s = "" if v is None else str(v)
            if len(s) > max_width:
                s = s[: max_width - 3] + "..."
            cells.append(s)
        str_rows.append(cells)
    widths = [len(h) for h in headers]
    for r in str_rows:
        for i, c in enumerate(r):
            if len(c) > widths[i]:
                widths[i] = len(c)
    sep = "-+-".join("-" * w for w in widths)
    print("  | ".join(h.ljust(widths[i]) for i, h in enumerate(headers)))
    print("  " + sep)
    for r in str_rows:
        print("  | ".join(c.ljust(widths[i]) for i, c in enumerate(r)))
