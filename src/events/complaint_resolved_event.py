from dataclasses import dataclass
from datetime import datetime


@dataclass
class ComplaintResolvedEvent:
    complaint_id: str
    resolution_id: str
    resolved_by_user_id: str
    created_at: datetime