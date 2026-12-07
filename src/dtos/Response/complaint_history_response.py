from dataclasses import dataclass
from typing import Optional


@dataclass
class ComplaintHistoryResponse:
    id: str
    complaint_id: str
    change_type: str
    previous_value: Optional[str]
    new_value: Optional[str]
    actor_user_id: str
    reason: Optional[str]
    created_at: str

    def to_dict(self):
        return {
            "id": self.id,
            "complaintId": self.complaint_id,
            "changeType": self.change_type,
            "previousValue": self.previous_value,
            "newValue": self.new_value,
            "actorUserId": self.actor_user_id,
            "reason": self.reason,
            "createdAt": self.created_at,
        }