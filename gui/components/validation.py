"""Client-side form validation helpers.

These mirror the backend's published constraints (email shape,
password 8-128 characters) so mistakes are caught next to the field
before submission. The backend remains the final authority — its
validation errors are always displayed verbatim when they occur.
"""

import re

from theme import COLORS

# Same shape the backend accepts: local@domain.tld, no whitespace.
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

PASSWORD_MIN = 8
PASSWORD_MAX = 128


def is_valid_email(value):
    return bool(value and EMAIL_RE.match(value.strip()))


def password_problem(value):
    """Return an error message, or '' when the password is acceptable."""
    value = value or ""
    if len(value) < PASSWORD_MIN:
        return "Password must be at least 8 characters."
    if len(value) > PASSWORD_MAX:
        return "Password must be at most 128 characters."
    return ""


def mark_invalid(widget, invalid=True):
    """Highlight a field with the error border (or restore it)."""
    try:
        widget.configure(
            border_color=COLORS["error"] if invalid else COLORS["border"])
    except Exception:
        pass


def set_field_error(label, widget, message):
    """Show `message` under the field and tint its border."""
    try:
        label.configure(text=message or "")
    except Exception:
        pass
    mark_invalid(widget, bool(message))
