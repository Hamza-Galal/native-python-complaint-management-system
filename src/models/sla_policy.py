from dataclasses import dataclass
from models.Enums.complaint_priority import ComplaintPriority


@dataclass(frozen=True)
class SlaPolicy:
    priority: ComplaintPriority
    target_hours: int
