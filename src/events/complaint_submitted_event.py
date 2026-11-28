from dataclasses import dataclass
from datetime import datetime


@dataclass
class ComplaintSubmittedEvent:
    complaint_id: str
    customer_id: str
    created_at: datetime