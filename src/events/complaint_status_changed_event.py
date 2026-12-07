from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class ComplaintStatusChangedEvent:
    complaint_id: str
    previous_status: str
    new_status: str
    actor_user_id: str
    reason: Optional[str]
    created_at: datetime