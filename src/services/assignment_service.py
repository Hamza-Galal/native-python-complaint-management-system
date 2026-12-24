import uuid
import threading
from datetime import datetime, timezone
from events.complaint_status_changed_event import ComplaintStatusChangedEvent
from models.Enums.user_role import UserRole
from models.Enums.complaint_status import ComplaintStatus
from models.Enums.history_change_type import HistoryChangeType
from models.Enums.status_groups import ACTIVE_STATUSES, FINAL_STATUSES
from models.complaint_history import ComplaintHistory
from events.complaint_assigned_event import ComplaintAssignedEvent
from events.complaint_unassigned_event import ComplaintUnassignedEvent
from exceptions.forbidden_exception import ForbiddenException
from exceptions.complaint_not_found_exception import ComplaintNotFoundException
from exceptions.agent_not_found_exception import AgentNotFoundException
from exceptions.invalid_agent_role_exception import InvalidAgentRoleException
from exceptions.agent_inactive_exception import AgentInactiveException
from exceptions.complaint_already_closed_exception import (
    ComplaintAlreadyClosedException
)
from exceptions.assignment_exception import AssignmentException
from validators.assignment_validator import AssignmentValidator


class AssignmentService:

    def __init__(
        self,
        complaint_repository,
        agent_repository,
        user_repository,
        history_repository,
        event_publisher,
        lock=None

    ):
        self.complaint_repository = complaint_repository
        self.agent_repository = agent_repository
        self.user_repository = user_repository
        self.history_repository = history_repository
        self.event_publisher = event_publisher
        self._lock = lock if lock is not None else threading.RLock()

    @staticmethod
    def _require_admin(actor):
        if actor.role != UserRole.ADMIN:
            raise ForbiddenException()

    def _get_complaint(self, complaint_id):
        complaint = self.complaint_repository.find_by_id(complaint_id)
        if complaint is None:
            raise ComplaintNotFoundException()
        return complaint

    def _record(self, complaint, previous, new, actor, now):
        self.history_repository.save(ComplaintHistory(
            id=str(uuid.uuid4()),
            complaint_id=complaint.id,
            change_type=HistoryChangeType.ASSIGNMENT,
            previous_value=previous,
            new_value=new,
            actor_user_id=actor.user_id,
            created_at=now,
        ))

    def assign(self, actor, complaint_id, request):
        self._require_admin(actor)
        agent_id = AssignmentValidator.validate_assign(request)

        with self._lock:
            complaint = self._get_complaint(complaint_id)

            agent = self.agent_repository.find_by_id(agent_id)
            if agent is None:
                raise AgentNotFoundException()

            user = self.user_repository.find_by_id(agent.user_id)
            if user is None or user.role != UserRole.AGENT:
                raise InvalidAgentRoleException()

            if not agent.is_active or not user.is_active:
                raise AgentInactiveException()

            if complaint.status in FINAL_STATUSES:
                raise ComplaintAlreadyClosedException()

            if complaint.status == ComplaintStatus.RESOLVED:
                raise AssignmentException(
                    "A resolved complaint cannot be assigned"
                )

            if complaint.assigned_agent_id == agent.id:
                raise AssignmentException(
                    "Complaint is already assigned to this agent"
                )

            previous = complaint.assigned_agent_id
            now = datetime.now(timezone.utc)

            complaint.assigned_agent_id = agent.id
            complaint.updated_at = now
            self.complaint_repository.update(complaint)

            self._record(complaint, previous, agent.id, actor, now)
            self.event_publisher.publish(ComplaintAssignedEvent(
                complaint_id=complaint.id,
                previous_agent_id=previous,
                new_agent_id=agent.id,
                actor_user_id=actor.user_id,
                created_at=now,
            ))
            return complaint

    def unassign(self, actor, complaint_id):
        self._require_admin(actor)

        with self._lock:
            complaint = self._get_complaint(complaint_id)

            if complaint.assigned_agent_id is None:
                raise AssignmentException("Complaint has no assigned agent")

            if complaint.status not in ACTIVE_STATUSES:
                raise AssignmentException(
                    "Only complaints in an active status can be unassigned"
                )

            previous = complaint.assigned_agent_id
            previous_status = complaint.status
            now = datetime.now(timezone.utc)

            complaint.assigned_agent_id = None
            if previous_status in (
                ComplaintStatus.IN_PROGRESS,
                ComplaintStatus.WAITING_FOR_CUSTOMER
            ):
                complaint.status = ComplaintStatus.UNDER_REVIEW
            complaint.updated_at = now
            self.complaint_repository.update(complaint)
            self._record(complaint, previous, None, actor, now)

            self.event_publisher.publish(ComplaintUnassignedEvent(
                complaint_id=complaint.id,
                previous_agent_id=previous,
                actor_user_id=actor.user_id,
                created_at=now,
            ))

            if complaint.status != previous_status:
                self.history_repository.save(ComplaintHistory(
                    id=str(uuid.uuid4()),
                    complaint_id=complaint.id,
                    change_type=HistoryChangeType.STATUS,
                    previous_value=previous_status.value,
                    new_value=complaint.status.value,
                    actor_user_id=actor.user_id,
                    created_at=now,
                ))
                self.event_publisher.publish(ComplaintStatusChangedEvent(
                    complaint_id=complaint.id,
                    previous_status=previous_status.value,
                    new_status=complaint.status.value,
                    actor_user_id=actor.user_id,
                    reason=None,
                    created_at=now,
                ))

            return complaint
