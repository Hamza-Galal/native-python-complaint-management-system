import uuid
import threading
from datetime import datetime, timezone

from events.audit_event import AuditEvent
from models.agent import Agent
from models.Enums.user_role import UserRole
from models.Enums.status_groups import ACTIVE_STATUSES
from exceptions.forbidden_exception import ForbiddenException
from exceptions.agent_not_found_exception import AgentNotFoundException
from exceptions.agent_access_denied_exception import AgentAccessDeniedException
from validators.agent_validator import AgentValidator


class AgentService:

    def __init__(
        self,
        agent_repository,
        user_repository,
        token_repository,
        complaint_repository,
        authentication_service,
        audit_event_repository=None,
        lock=None
    ):
        self.agent_repository = agent_repository
        self.user_repository = user_repository
        self.token_repository = token_repository
        self.complaint_repository = complaint_repository
        self.authentication_service = authentication_service
        self.audit_event_repository = audit_event_repository
        self._lock = lock if lock is not None else threading.RLock()

    def _audit(self, event_type, user_id, details):
        if self.audit_event_repository is None:
            return

        self.audit_event_repository.save(AuditEvent(
            event_type=event_type,
            user_id=user_id,
            created_at=datetime.now(timezone.utc),
            details=details
        ))

    @staticmethod
    def _require_admin(actor):
        if actor.role != UserRole.ADMIN:
            raise ForbiddenException()

    def _find(self, agent_id) -> Agent:
        agent = self.agent_repository.find_by_id(agent_id)

        if agent is None:
            raise AgentNotFoundException()

        return agent

    def _get_accessible(self, actor, agent_id) -> Agent:
        """ADMIN any agent; an AGENT only themselves; others are refused."""

        if actor.role not in (UserRole.ADMIN, UserRole.AGENT):
            raise AgentAccessDeniedException()

        agent = self._find(agent_id)

        if actor.role == UserRole.AGENT and actor.agent_id != agent.id:
            raise AgentAccessDeniedException()

        return agent

    def create(self, actor, request) -> Agent:
        self._require_admin(actor)

        name, email, password = AgentValidator.validate_create(request)

        with self._lock:
            user = self.authentication_service.create_user(
                name, email, password, UserRole.AGENT
            )

            agent = None

            try:
                agent = self.agent_repository.save(Agent(
                    id=str(uuid.uuid4()),
                    user_id=user.id,
                    name=user.name,
                    email=user.email,
                ))

                user.agent_id = agent.id

                if self.user_repository.update(user) is None:
                    raise RuntimeError("Failed to update agent user")

            except Exception:
                if agent is not None:
                    self.agent_repository.delete(agent.id)

                self.user_repository.delete(user.id)

                raise

        self._audit("AGENT_CREATED", actor.user_id, {"agentId": agent.id})

        return agent

    def get_all(self, actor) -> list[Agent]:
        self._require_admin(actor)
        return self.agent_repository.find_all()

    def get_by_id(self, actor, agent_id) -> Agent:
        return self._get_accessible(actor, agent_id)

    def update(self, actor, agent_id, request) -> Agent:
        self._require_admin(actor)

        name = AgentValidator.validate_name(request.name)

        with self._lock:
            agent = self._find(agent_id)

            user = self.user_repository.find_by_id(agent.user_id)

            if user is None:
                raise RuntimeError(
                    "Cannot update agent: linked user was not found"
                )

            # Save the original values for rollback.
            old_agent_name = agent.name
            old_agent_updated_at = agent.updated_at
            old_user_name = user.name

            try:
                # Update both profiles.
                agent.name = name
                agent.updated_at = datetime.now(timezone.utc)

                if self.agent_repository.update(agent) is None:
                    raise RuntimeError("Failed to update agent profile")

                user.name = name

                if self.user_repository.update(user) is None:
                    raise RuntimeError("Failed to update user profile")

            except Exception:
                # Restore the original agent values.
                agent.name = old_agent_name
                agent.updated_at = old_agent_updated_at

                # Restore the original user value.
                user.name = old_user_name

                # Persist the rollback.
                self.agent_repository.update(agent)
                self.user_repository.update(user)

                raise

        self._audit("AGENT_UPDATED", actor.user_id, {"agentId": agent.id})

        return agent

    def set_status(self, actor, agent_id, active) -> Agent:
        self._require_admin(actor)
        AgentValidator.validate_active(active)

        with self._lock:
            agent = self._find(agent_id)

            if active == agent.is_active:
                return agent

            user = self.user_repository.find_by_id(agent.user_id)

            if active:
                agent.is_active = True
                agent.updated_at = datetime.now(timezone.utc)

                self.agent_repository.update(agent)

                if user is not None:
                    user.is_active = True
                    self.user_repository.update(user)

                event_type = "AGENT_REACTIVATED"

            else:
                self.agent_repository.deactivate(agent.id)

                if user is not None:
                    self.user_repository.deactivate(user.id)
                    self.token_repository.delete_all_by_user_id(user.id)

                event_type = "AGENT_DEACTIVATED"

        self._audit(event_type, actor.user_id, {"agentId": agent.id})

        return agent

    def get_workload(self, actor, agent_id) -> dict:
        agent = self._get_accessible(actor, agent_id)

        assigned = self.complaint_repository.find_by_assigned_agent_id(
            agent.id
        )

        active = [c for c in assigned if c.status in ACTIVE_STATUSES]

        return {
            "agentId": agent.id,
            "activeComplaints": len(active),
            "totalAssigned": len(assigned),
        }