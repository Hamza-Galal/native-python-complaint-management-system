from dtos.Response.audit_log_response import AuditLogResponse


class AuditLogMapper:

    @staticmethod
    def to_response(log) -> AuditLogResponse:
        return AuditLogResponse(
            id=log.id,
            actor_user_id=log.actor_user_id,
            actor_role=log.actor_role,
            action=log.action,
            entity_type=log.entity_type,
            entity_id=log.entity_id,
            timestamp=log.timestamp.isoformat(),
            details=log.details,
        )
