from dataclasses import dataclass
from typing import Optional


@dataclass
class NotificationResponse:
    id: str
    recipient_user_id: str
    type: str
    message: str
    complaint_id: Optional[str]
    read: bool
    created_at: str

    def to_dict(self):
        return {
            "id": self.id,
            "recipientUserId": self.recipient_user_id,
            "type": self.type,
            "message": self.message,
            "complaintId": self.complaint_id,
            "read": self.read,
            "createdAt": self.created_at,
        }
