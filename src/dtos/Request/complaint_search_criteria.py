
from dataclasses import dataclass
from typing import Optional

from models.Enums.complaint_status import ComplaintStatus
from models.Enums.complaint_priority import ComplaintPriority


@dataclass
class ComplaintSearchCriteria:
    status: Optional[ComplaintStatus] = None
    priority: Optional[ComplaintPriority] = None
    category_id: Optional[str] = None
    search: Optional[str] = None
    sort_by: str = "createdAt"
    sort_direction: str = "DESC"
    page: int = 0
    size: int = 10
