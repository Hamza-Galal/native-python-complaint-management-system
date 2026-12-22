from abc import ABC, abstractmethod

from models.audit_log import AuditLog


class AuditLogRepository(ABC):

    @abstractmethod
    def save(self, log: AuditLog) -> AuditLog:
        pass

    @abstractmethod
    def find_all(self) -> list[AuditLog]:
        pass

    @abstractmethod
    def find_by_entity_type(self, entity_type: str) -> list[AuditLog]:
        pass

    @abstractmethod
    def find_by_actor(self, actor_user_id: str) -> list[AuditLog]:
        pass
