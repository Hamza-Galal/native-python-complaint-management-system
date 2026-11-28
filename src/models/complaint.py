from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from models.Enums.complaint_status import ComplaintStatus
from models.Enums.complaint_priority import ComplaintPriority


def _now():
    return datetime.now(timezone.utc)


@dataclass
class Complaint:
    id: str
    title: str
    description: str
    category_id: str
    customer_id: str

    status: ComplaintStatus = ComplaintStatus.SUBMITTED
    priority: ComplaintPriority = ComplaintPriority.MEDIUM
    assigned_agent_id: Optional[str] = None

    created_at: datetime = field(default_factory=_now)
    updated_at: datetime = field(default_factory=_now)

    first_response_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    reopened_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None