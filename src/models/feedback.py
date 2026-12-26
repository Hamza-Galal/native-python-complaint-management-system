from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


def _now():
    return datetime.now(timezone.utc)


@dataclass
class Feedback:
    id: str
    complaint_id: str
    customer_id: str
    rating: int
    comment: Optional[str] = None
    created_at: datetime = field(default_factory=_now)
    agent_id: str | None = None