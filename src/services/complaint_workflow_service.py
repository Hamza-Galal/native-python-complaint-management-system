import uuid
import threading
from datetime import datetime, timezone
from models.Enums.complaint_priority import ComplaintPriority
from models.Enums.status_groups import FINAL_STATUSES
from exceptions.assignment_exception import AssignmentException
from exceptions.validation_exception import ValidationException
from exceptions.complaint_already_closed_exception import (ComplaintAlreadyClosedException)
from models.Enums.user_role import UserRole
from models.Enums.complaint_status import ComplaintStatus
from models.Enums.history_change_type import HistoryChangeType
from models.complaint_history import ComplaintHistory
from events.complaint_status_changed_event import ComplaintStatusChangedEvent
from exceptions.complaint_not_found_exception import ComplaintNotFoundException
from exceptions.complaint_access_denied_exception import (
    ComplaintAccessDeniedException
)
from exceptions.status_update_exception import StatusUpdateException
from validators.status_transition_validator import StatusTransitionValidator


class ComplaintWorkflowService:

    def __init__(self, complaint_repository, history_repository,
                 authorization_service, event_publisher, lock=None):
        self.complaint_repository = complaint_repository
        self.history_repository = history_repository
        self.authorization_service = authorization_service
        self.event_publisher = event_publisher
        self._lock = lock if lock is not None else threading.RLock()

    def _get_complaint(self, complaint_id):
        complaint = self.complaint_repository.find_by_id(complaint_id)
        if complaint is None:
            raise ComplaintNotFoundException()
        return complaint

    def change_status(self, actor, complaint_id, request):
        # Customers never manage status (checked before the lookup so they
        # can't probe which complaint ids exist).
        if actor.role == UserRole.CUSTOMER:
            raise ComplaintAccessDeniedException(
                "Customers cannot change complaint status"
            )

        target, reason = StatusTransitionValidator.validate_request(request)

        with self._lock:
            complaint = self._get_complaint(complaint_id)

            if not self.authorization_service.can_manage_complaint(
                actor, complaint
            ):
                raise ComplaintAccessDeniedException(
                    "Only the assigned agent or an admin can change "
                    "this complaint's status"
                )
            if (target == ComplaintStatus.IN_PROGRESS
                    and complaint.assigned_agent_id is None):
                raise AssignmentException("Assign an agent before starting work")
            
            return self.apply_transition(
                actor, complaint, target, reason, via_status_endpoint=True
            )
    def change_priority(self, actor, complaint_id, value):
        if actor.role == UserRole.CUSTOMER:
            raise ComplaintAccessDeniedException(
                "Customers cannot change complaint priority"
            )
        try:
            priority = ComplaintPriority(value)
        except ValueError:
            raise ValidationException(
                "priority must be LOW, MEDIUM, HIGH or URGENT"
            )

        with self._lock:
            complaint = self._get_complaint(complaint_id)
            if not self.authorization_service.can_manage_complaint(
                actor, complaint
            ):
                raise ComplaintAccessDeniedException()
            if complaint.status in FINAL_STATUSES:
                raise ComplaintAlreadyClosedException()
            if complaint.priority == priority:
                return complaint

            previous = complaint.priority
            now = datetime.now(timezone.utc)
            complaint.priority = priority
            complaint.updated_at = now
            self.complaint_repository.update(complaint)
            self.history_repository.save(ComplaintHistory(
                id=str(uuid.uuid4()),
                complaint_id=complaint.id,
                change_type=HistoryChangeType.PRIORITY,
                previous_value=previous.value,
                new_value=priority.value,
                actor_user_id=actor.user_id,
                created_at=now,
            ))
            return complaint
 
    def apply_transition(self, actor, complaint, target, reason=None,
                         via_status_endpoint=False):
        """Reusable by resolve/reopen/close (Assignment 9).
        Caller holds the lock and has checked permissions."""
        previous = complaint.status
        StatusTransitionValidator.validate_transition(
            previous, target, via_status_endpoint
        )

        now = datetime.now(timezone.utc)
        snapshot = (complaint.status, complaint.updated_at,
                    complaint.first_response_at)

        complaint.status = target
        complaint.updated_at = now
        if (previous == ComplaintStatus.SUBMITTED
                and complaint.first_response_at is None):
            complaint.first_response_at = now

        try:
            if self.complaint_repository.update(complaint) is None:
                raise StatusUpdateException("The complaint no longer exists")
            self.history_repository.save(ComplaintHistory(
                id=str(uuid.uuid4()),
                complaint_id=complaint.id,
                change_type=HistoryChangeType.STATUS,
                previous_value=previous.value,
                new_value=target.value,
                actor_user_id=actor.user_id,
                reason=reason,
                created_at=now,
            ))
        except StatusUpdateException:
            (complaint.status, complaint.updated_at,
             complaint.first_response_at) = snapshot
            raise
        except Exception as exception:
            (complaint.status, complaint.updated_at,
             complaint.first_response_at) = snapshot
            self.complaint_repository.update(complaint)
            raise StatusUpdateException() from exception

        self.event_publisher.publish(ComplaintStatusChangedEvent(
            complaint_id=complaint.id,
            previous_status=previous.value,
            new_status=target.value,
            actor_user_id=actor.user_id,
            reason=reason,
            created_at=now,
        ))
        return complaint

    # GET /api/complaints/{id}/history
    def get_history(self, actor, complaint_id):
        complaint = self._get_complaint(complaint_id)

        if not self.authorization_service.can_view_complaint(actor, complaint):
            raise ComplaintAccessDeniedException()

        records = self.history_repository.find_by_complaint_id(complaint.id)

        # Customers see status changes only.
        if actor.role == UserRole.CUSTOMER:
            records = [r for r in records
                       if r.change_type == HistoryChangeType.STATUS]

        return sorted(records, key=lambda r: r.created_at)  # oldest first