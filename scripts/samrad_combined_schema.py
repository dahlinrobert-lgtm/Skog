"""Diagnostic-only date-time enforcement; never modifies production validator.

RFC3339-shaped calendar timestamps with explicit offset; conservatively
reject leap seconds (Python datetime has no leap-second calendar).
"""
from datetime import datetime
import re

STAMP = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})[Tt]"
                   r"([0-9]{2}):([0-9]{2}):([0-9]{2})(?:\.[0-9]+)?"
                   r"(?:[Zz]|[+-]([0-9]{2}):([0-9]{2}))")


def valid_date_time(value):
    # JSON Schema handles the declared string type separately.
    if not isinstance(value, str):
        return True
    match = STAMP.fullmatch(value)
    if not match:
        return False
    year, month, day, hour, minute, second, off_h, off_m = match.groups()
    if off_h is not None and (int(off_h) > 23 or int(off_m) > 59):
        return False
    try:
        datetime(*map(int, (year, month, day, hour, minute, second)))
    except ValueError:
        return False
    return True


def strict_format_checker():
    from jsonschema import FormatChecker
    checker = FormatChecker()
    # Instance registration only: do not affect other callers or validators.
    checker.checks("date-time")(valid_date_time)
    return checker
