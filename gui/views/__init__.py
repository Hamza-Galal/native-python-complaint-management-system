"""Shared helpers for the role dashboards."""

from theme import ACTIVE_STATUSES


def compute_stats(complaints):
    """Derive dashboard counters from real complaint data.

    Never fabricates numbers - everything is counted from the list
    returned by the backend (which already applies role visibility).
    """
    def count(status):
        return sum(1 for c in complaints if c.get("status") == status)

    return {
        "total": len(complaints),
        "open": sum(
            1 for c in complaints
            if c.get("status") in ACTIVE_STATUSES
        ),
        "in_progress": count("IN_PROGRESS"),
        "resolved": count("RESOLVED"),
        "waiting": count("WAITING_FOR_CUSTOMER"),
    }


def status_breakdown(complaints):
    """status -> count for every complaint in the list."""
    counts = {}
    for complaint in complaints:
        status = complaint.get("status", "?")
        counts[status] = counts.get(status, 0) + 1
    return counts
