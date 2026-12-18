from dataclasses import dataclass
from datetime import datetime


@dataclass
class ComplaintPriorityChangedEvent:
    complaint_id: str
    previous_priority: str
    new_priority: str
    actor_user_id: str
    reason: str | None
    created_at: datetime
