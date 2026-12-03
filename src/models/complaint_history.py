from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from models.Enums.history_change_type import HistoryChangeType


def _now():
    return datetime.now(timezone.utc)


@dataclass
class ComplaintHistory:
    id: str
    complaint_id: str
    change_type: HistoryChangeType
    previous_value: Optional[str]
    new_value: Optional[str]
    actor_user_id: str
    reason: Optional[str] = None
    created_at: datetime = field(default_factory=_now)
