from dataclasses import dataclass
from datetime import datetime


@dataclass
class ComplaintEscalatedEvent:
    complaint_id: str
    event_type: str
    priority_at_escalation: str
    deadline: datetime
    created_at: datetime
