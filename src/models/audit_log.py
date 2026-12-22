from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass(frozen=True)
class AuditLog:
    """Immutable audit record (never edited after it is written)."""
    id: str
    actor_user_id: Optional[str]
    actor_role: str
    action: str
    entity_type: str
    entity_id: Optional[str]
    timestamp: datetime
    details: str
