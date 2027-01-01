"""Small helpers for writing observations in plain language."""

from datetime import datetime


def days_between(earlier: datetime, later: datetime) -> int:
    return max(0, (later - earlier).days)


def ago(moment: datetime, now: datetime) -> str:
    days = days_between(moment, now)
    if days == 0:
        return "today"
    if days < 60:
        return f"{plural(days, 'day')} ago"
    if days < 730:
        return f"{days // 30} months ago"
    return f"{days // 365} years ago"


def plural(count: int, noun: str, many: str | None = None) -> str:
    return f"{count:,} {noun if count == 1 else many or noun + 's'}"


def percent(fraction: float) -> str:
    return f"{fraction * 100:.0f}%"
