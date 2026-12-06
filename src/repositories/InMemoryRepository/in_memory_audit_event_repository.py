import threading

from events.audit_event import AuditEvent
from repositories.audit_event_repository import AuditEventRepository


class InMemoryAuditEventRepository(AuditEventRepository):

    def __init__(self):
        self.events = []
        self._lock = threading.RLock()

    def save(self, event: AuditEvent) -> AuditEvent:
        with self._lock:
            self.events.append(event)
            return event

    def find_all(self) -> list[AuditEvent]:
        with self._lock:
            return list(self.events)

    def find_by_user_id(self, user_id: str) -> list[AuditEvent]:
        with self._lock:
            return [e for e in self.events if e.user_id == user_id]