from dataclasses import dataclass
from typing import Optional


@dataclass
class AuditLogResponse:
    id: str
    actor_user_id: Optional[str]
    actor_role: str
    action: str
    entity_type: str
    entity_id: Optional[str]
    timestamp: str
    details: str

    def to_dict(self):
        return {
            "id": self.id,
            "actorUserId": self.actor_user_id,
            "actorRole": self.actor_role,
            "action": self.action,
            "entityType": self.entity_type,
            "entityId": self.entity_id,
            "timestamp": self.timestamp,
            "details": self.details,
        }
