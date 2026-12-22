import re
import uuid
from datetime import datetime, timezone

from models.audit_log import AuditLog
from models.Enums.audit_entity_type import AuditEntityType
from models.Enums.user_role import UserRole
from exceptions.audit_log_access_denied_exception import (
    AuditLogAccessDeniedException
)
from exceptions.invalid_search_parameter_exception import (
    InvalidSearchParameterException
)
from validators.pagination_validator import PaginationValidator
from utils.page_utils import paginate


class AuditLogService:

    DETAILS_MAX = 300
    # Keys whose values must never be written to the audit trail.
    SENSITIVE_KEY = re.compile(
        r"password|passwd|hash|salt|token|secret|authorization|content",
        re.IGNORECASE
    )

    def __init__(self, audit_log_repository):
        self.audit_log_repository = audit_log_repository

    @classmethod
    def build_details(cls, details) -> str:
        """Turn details into short, non-sensitive text."""
        if details is None:
            return ""
        if isinstance(details, str):
            text = details
        else:
            parts = [
                f"{key}={value}"
                for key, value in details.items()
                if not cls.SENSITIVE_KEY.search(str(key))
            ]
            text = "; ".join(parts)
        return text[:cls.DETAILS_MAX]

    def record(
        self,
        actor_user_id,
        actor_role,
        action,
        entity_type,
        entity_id,
        details=None,
        timestamp=None
    ) -> AuditLog:
        log = AuditLog(
            id=str(uuid.uuid4()),
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            timestamp=timestamp or datetime.now(timezone.utc),
            details=self.build_details(details),
        )
        return self.audit_log_repository.save(log)

    def get_logs(self, actor, query_params) -> dict:
        if actor.role != UserRole.ADMIN:
            raise AuditLogAccessDeniedException()

        entity_type = self._validate_entity_type(
            query_params.get("entityType")
        )
        actor_id = self._validate_actor_id(query_params.get("actorId"))
        pagination = PaginationValidator.validate_pagination(query_params)

        logs = self.audit_log_repository.find_all()
        if entity_type is not None:
            wanted = {
                log.id for log in
                self.audit_log_repository.find_by_entity_type(entity_type)
            }
            logs = [log for log in logs if log.id in wanted]
        if actor_id is not None:
            wanted = {
                log.id for log in
                self.audit_log_repository.find_by_actor(actor_id)
            }
            logs = [log for log in logs if log.id in wanted]

        # Newest first; the repository keeps insertion order, so reversing
        # first makes equal timestamps come out newest-written first.
        logs = sorted(
            reversed(logs), key=lambda log: log.timestamp, reverse=True
        )

        from mappers.audit_log_mapper import AuditLogMapper
        result = paginate(logs, **pagination)
        result["content"] = [
            AuditLogMapper.to_response(log).to_dict()
            for log in result["content"]
        ]
        return result

    @staticmethod
    def _validate_entity_type(value):
        if value is None:
            return None
        if not isinstance(value, str) or value not in AuditEntityType.__members__:
            raise InvalidSearchParameterException(
                "entityType must be one of: "
                + ", ".join(AuditEntityType.__members__)
            )
        return value

    @staticmethod
    def _validate_actor_id(value):
        if value is None:
            return None
        if not isinstance(value, str) or not value.strip():
            raise InvalidSearchParameterException(
                "actorId must be a non-empty value"
            )
        return value.strip()
