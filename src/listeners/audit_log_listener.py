from models.Enums.user_role import UserRole


class AuditLogListener:
    """Turns events into audit records. Never stores passwords, hashes,
    tokens or the content of comments."""

    SYSTEM = "SYSTEM"

    # AuditEvent type prefix -> (entity type, key in details holding its id)
    AUDIT_EVENT_ENTITIES = {
        "CUSTOMER": ("CUSTOMER", "customerId"),
        "AGENT": ("AGENT", "agentId"),
        "CATEGORY": ("CATEGORY", "categoryId"),
        "FEEDBACK": ("FEEDBACK", "feedbackId"),
    }

    def __init__(self, audit_log_service, user_repository, customer_repository):
        self.audit_log_service = audit_log_service
        self.user_repository = user_repository
        self.customer_repository = customer_repository

    def _role_of(self, user_id):
        user = self.user_repository.find_by_id(user_id) if user_id else None
        if user is None:
            return self.SYSTEM
        return user.role.value

    def _record(self, actor_user_id, action, entity_type, entity_id,
                details, timestamp):
        self.audit_log_service.record(
            actor_user_id=actor_user_id,
            actor_role=self._role_of(actor_user_id),
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
            timestamp=timestamp,
        )

    def _complaint(self, event, action, actor_user_id, details):
        self._record(
            actor_user_id, action, "COMPLAINT", event.complaint_id,
            details, event.created_at
        )

    # ---- complaint events

    def on_submitted(self, event):
        customer = self.customer_repository.find_by_id(event.customer_id)
        self._complaint(
            event, "COMPLAINT_SUBMITTED",
            customer.user_id if customer else None,
            {"customerId": event.customer_id}
        )

    def on_assigned(self, event):
        self._complaint(
            event, "COMPLAINT_ASSIGNED", event.actor_user_id,
            {"previousAgentId": event.previous_agent_id,
             "newAgentId": event.new_agent_id}
        )

    def on_unassigned(self, event):
        self._complaint(
            event, "COMPLAINT_UNASSIGNED", event.actor_user_id,
            {"previousAgentId": event.previous_agent_id}
        )

    def on_status_changed(self, event):
        self._complaint(
            event, "COMPLAINT_STATUS_CHANGED", event.actor_user_id,
            {"status": f"{event.previous_status} -> {event.new_status}"}
        )

    def on_resolved(self, event):
        self._complaint(
            event, "COMPLAINT_RESOLVED", event.resolved_by_user_id,
            {"resolutionId": event.resolution_id}
        )

    def on_reopened(self, event):
        self._complaint(
            event, "COMPLAINT_REOPENED", event.actor_user_id, "reopened"
        )

    def on_new_comment(self, event):
        # Only the fact that a comment exists - never its content.
        self._complaint(
            event, "COMMENT_ADDED", event.author_user_id,
            {"commentId": event.comment_id,
             "internal": str(event.is_internal).lower()}
        )

    def on_priority_changed(self, event):
        self._complaint(
            event, "COMPLAINT_PRIORITY_CHANGED", event.actor_user_id,
            {"priority": f"{event.previous_priority} -> {event.new_priority}"}
        )

    def on_escalated(self, event):
        self._complaint(
            event, "COMPLAINT_ESCALATED", None,
            {"eventType": event.event_type,
             "priority": event.priority_at_escalation,
             "deadline": event.deadline.isoformat()}
        )

    # ---- AuditEvent (register, login, customer/agent/category, feedback)

    def on_audit_event(self, event):
        action = event.event_type
        prefix = action.split("_")[0]
        details = dict(event.details or {})

        user_id = event.user_id
        if user_id in (None, "", "unknown"):
            user_id = None

        if prefix in self.AUDIT_EVENT_ENTITIES:
            entity_type, id_key = self.AUDIT_EVENT_ENTITIES[prefix]
            entity_id = details.get(id_key)
        else:
            entity_type, entity_id = "USER", user_id

        self._record(
            user_id, action, entity_type, entity_id, details,
            event.created_at
        )
