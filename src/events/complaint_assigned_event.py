from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class ComplaintAssignedEvent:
    complaint_id: str
    previous_agent_id: Optional[str]
    new_agent_id: str
    actor_user_id: str
    created_at: datetime
