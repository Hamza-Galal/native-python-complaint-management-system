import threading

from models.audit_log import AuditLog
from repositories.audit_log_repository import AuditLogRepository


class InMemoryAuditLogRepository(AuditLogRepository):

    def __init__(self):
        self.logs = []
        self._lock = threading.RLock()

    def save(self, log: AuditLog) -> AuditLog:
        with self._lock:
            self.logs.append(log)
            return log

    def find_all(self) -> list[AuditLog]:
        with self._lock:
            return list(self.logs)

    def find_by_entity_type(self, entity_type: str) -> list[AuditLog]:
        with self._lock:
            return [l for l in self.logs if l.entity_type == entity_type]

    def find_by_actor(self, actor_user_id: str) -> list[AuditLog]:
        with self._lock:
            return [l for l in self.logs if l.actor_user_id == actor_user_id]
