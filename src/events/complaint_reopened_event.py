from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class ComplaintReopenedEvent:
    complaint_id: str
    actor_user_id: str
    reason: Optional[str]
    created_at: datetime