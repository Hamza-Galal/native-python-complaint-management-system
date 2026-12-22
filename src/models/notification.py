from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from models.Enums.notification_type import NotificationType


@dataclass
class Notification:
    id: str
    recipient_user_id: str
    type: NotificationType
    message: str
    complaint_id: Optional[str]
    read: bool
    created_at: datetime
