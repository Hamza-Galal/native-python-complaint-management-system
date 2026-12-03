from dataclasses import dataclass
from datetime import datetime


@dataclass
class ComplaintUnassignedEvent:
    complaint_id: str
    previous_agent_id: str
    actor_user_id: str
    created_at: datetime
