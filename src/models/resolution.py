from dataclasses import dataclass, field
from datetime import datetime, timezone


def _now():
    return datetime.now(timezone.utc)


@dataclass
class Resolution:
    id: str
    complaint_id: str
    resolved_by_user_id: str
    resolution_details: str
    resolved_at: datetime = field(default_factory=_now)