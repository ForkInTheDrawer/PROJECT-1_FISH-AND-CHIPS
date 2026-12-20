# Refactored from main.py


import sys
from pathlib import Path

def resource_path(relative_path):
    meipass = getattr(sys, '_MEIPASS', None)
    if meipass:
        base_path = Path(meipass)
    else:
        base_path = Path(__file__).resolve().parent

    return base_path / relative_path


def format_short(value):
    value = float(value)
    sign = "-" if value < 0 else ""
    value = abs(value)
    for limit, suffix in (
        (1_000_000_000_000, "T"),
        (1_000_000_000, "B"),
        (1_000_000, "M"),
        (1_000, "K"),
    ):
        if value >= limit:
            return sign + f"{value / limit:.1f}".removesuffix(".0") + suffix
    return f"{sign} {value:,.0f}"