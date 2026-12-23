"""TELLAR UI: number formatting helpers. Presentation only; no calculation."""


def fmt_money(value, compact=False, decimals=0):
    if value is None or value != value:  # NaN check without importing pandas
        return "n/a"
    sign = "-" if value < 0 else ""
    value = abs(value)
    if compact:
        if value >= 1_000_000:
            return f"{sign}${value / 1_000_000:.1f}M"
        if value >= 1_000:
            return f"{sign}${value / 1_000:.0f}K"
        return f"{sign}${value:.0f}"
    return f"{sign}${value:,.{decimals}f}"


def fmt_pct(value, decimals=1, signed=False):
    if value is None or value != value:
        return "n/a"
    sign = "+" if signed and value > 0 else ""
    return f"{sign}{value * 100:.{decimals}f}%"


def fmt_pct_points(value, decimals=1, signed=True):
    if value is None or value != value:
        return "n/a"
    sign = "+" if signed and value > 0 else ""
    return f"{sign}{value:.{decimals}f} pts"


def fmt_period(ts):
    return ts.strftime("%b %Y")


def fmt_period_range(start, end):
    if start == end:
        return fmt_period(start)
    return f"{fmt_period(start)} – {fmt_period(end)}"


def delta_class(value, invert=False):
    """CSS class for a directional delta. invert=True when a negative number
    is favorable (e.g. an expense ratio falling)."""
    if value is None or value != value or value == 0:
        return "delta-neutral"
    positive = value > 0
    if invert:
        positive = not positive
    return "delta-positive" if positive else "delta-negative"
