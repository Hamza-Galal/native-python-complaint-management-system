
import uuid
import threading
from datetime import datetime, timedelta, timezone

from exceptions.assignment_exception import AssignmentException
from models.Enums.user_role import UserRole
from models.Enums.complaint_status import ComplaintStatus
from models.Enums.history_change_type import HistoryChangeType
from models.complaint_history import ComplaintHistory
from models.resolution import Resolution

from events.complaint_resolved_event import ComplaintResolvedEvent
from events.complaint_reopened_event import ComplaintReopenedEvent
from events.complaint_status_changed_event import ComplaintStatusChangedEvent
from events.complaint_unassigned_event import ComplaintUnassignedEvent

from exceptions.complaint_not_found_exception import ComplaintNotFoundException
from exceptions.complaint_access_denied_exception import (
    ComplaintAccessDeniedException
)
from exceptions.complaint_already_closed_exception import (
    ComplaintAlreadyClosedException
)
from exceptions.resolution_not_allowed_exception import (
    ResolutionNotAllowedException
)
from exceptions.reopening_not_allowed_exception import (
    ReopeningNotAllowedException
)
from exceptions.status_update_exception import StatusUpdateException

from validators.resolution_validator import ResolutionValidator
from validators.status_transition_validator import StatusTransitionValidator


S = ComplaintStatus


class ResolutionService:

    REOPEN_PERIOD_DAYS = 7

    def __init__(
        self,
        complaint_repository,
        resolution_repository,
        history_repository,
        authorization_service,
        event_publisher,
        lock=None,
        agent_repository=None
    ):
        self.complaint_repository = complaint_repository
        self.resolution_repository = resolution_repository
        self.history_repository = history_repository
        self.authorization_service = authorization_service
        self.event_publisher = event_publisher
        self.agent_repository = agent_repository
        self._lock = lock if lock is not None else threading.RLock()

    def _get_complaint(self, complaint_id):
        complaint = self.complaint_repository.find_by_id(complaint_id)

        if complaint is None:
            raise ComplaintNotFoundException()

        return complaint

    @staticmethod
    def _snapshot(complaint):
        return (
            complaint.status,
            complaint.updated_at,
            complaint.first_response_at,
            complaint.resolved_at,
            complaint.reopened_at,
            complaint.closed_at,
            complaint.assigned_agent_id
        )

    @staticmethod
    def _restore(complaint, snapshot):
        (
            complaint.status,
            complaint.updated_at,
            complaint.first_response_at,
            complaint.resolved_at,
            complaint.reopened_at,
            complaint.closed_at,
            complaint.assigned_agent_id
        ) = snapshot

    def _persist(
        self,
        complaint,
        snapshot,
        previous,
        actor,
        now,
        reason=None,
        resolution=None
    ):
        """
        Persist complaint, optional resolution and status history.

        If any operation fails, restore all repository records
        to their original state to prevent orphaned records.
        """

        # Take snapshots BEFORE making any changes.
        resolution_snapshot = dict(
            self.resolution_repository.resolutions
        )

        history_snapshot = list(
            self.history_repository.records
        )

        try:
            # Save complaint first.
            if self.complaint_repository.update(complaint) is None:
                raise StatusUpdateException(
                    "The complaint no longer exists"
                )

            # Save resolution only after complaint update succeeds.
            if resolution is not None:
                self.resolution_repository.save(resolution)

            # Save status history.
            self.history_repository.save(ComplaintHistory(
                id=str(uuid.uuid4()),
                complaint_id=complaint.id,
                change_type=HistoryChangeType.STATUS,
                previous_value=previous.value,
                new_value=complaint.status.value,
                actor_user_id=actor.user_id,
                reason=reason,
                created_at=now,
            ))

        except Exception as exception:

            # Restore the complaint object.
            self._restore(complaint, snapshot)

            # Restore resolution records.
            # This removes a resolution that may have been saved
            # before a later operation failed.
            self.resolution_repository.resolutions.clear()
            self.resolution_repository.resolutions.update(
                resolution_snapshot
            )

            # Restore history records.
            self.history_repository.records[:] = history_snapshot

            # Persist the original complaint state.
            self.complaint_repository.update(complaint)

            if isinstance(exception, StatusUpdateException):
                raise

            raise StatusUpdateException(
                "Failed to persist resolution operation"
            ) from exception

    def _latest_resolved_at(self, complaint):
        resolved_at = complaint.resolved_at

        if resolved_at is None:
            resolutions = self.resolution_repository.find_by_complaint_id(
                complaint.id
            )

            if resolutions:
                resolved_at = resolutions[-1].resolved_at

        if resolved_at is not None and resolved_at.tzinfo is None:
            resolved_at = resolved_at.replace(tzinfo=timezone.utc)

        return resolved_at

    def resolve(self, actor, complaint_id, request):

        if actor.role == UserRole.CUSTOMER:
            raise ComplaintAccessDeniedException(
                "Customers cannot resolve complaints"
            )

        details = ResolutionValidator.validate_resolve(request)

        with self._lock:
            complaint = self._get_complaint(complaint_id)

            if not self.authorization_service.can_manage_complaint(
                actor, complaint
            ):
                raise ComplaintAccessDeniedException(
                    "Only the assigned agent or an admin can resolve "
                    "this complaint"
                )

            if complaint.status != S.IN_PROGRESS:
                raise ResolutionNotAllowedException(
                    "A complaint can be resolved only when it is "
                    f"IN_PROGRESS (current status: {complaint.status.value})"
                )

            if complaint.assigned_agent_id is None:
                raise AssignmentException(
                    "Assign an agent before resolving"
                )

            previous = complaint.status
            snapshot = self._snapshot(complaint)
            now = datetime.now(timezone.utc)

            complaint.status = S.RESOLVED
            complaint.resolved_at = now
            complaint.updated_at = now
            
            if complaint.first_response_at is None:
                complaint.first_response_at = now
          
            # Resolving a complaint is not necessarily its first response.

            resolution = Resolution(
                id=str(uuid.uuid4()),
                complaint_id=complaint.id,
                resolved_by_user_id=actor.user_id,
                resolution_details=details,
                resolved_at=now,
            )

            self._persist(
                complaint,
                snapshot,
                previous,
                actor,
                now,
                resolution=resolution
            )

            # Publish only after successful persistence.
            self.event_publisher.publish(ComplaintResolvedEvent(
                complaint_id=complaint.id,
                resolution_id=resolution.id,
                resolved_by_user_id=actor.user_id,
                created_at=now,
            ))

            return complaint

    def reopen(self, actor, complaint_id, request):

        if actor.role == UserRole.AGENT:
            raise ComplaintAccessDeniedException(
                "Only the complaint's customer or an admin can reopen it"
            )

        with self._lock:
            complaint = self._get_complaint(complaint_id)

            if not self.authorization_service.can_view_complaint(
                actor, complaint
            ):
                raise ComplaintAccessDeniedException(
                    "Only the complaint's customer or an admin can reopen it"
                )

            reason = ResolutionValidator.validate_reopen(request)

            if complaint.status == S.CLOSED:
                raise ComplaintAlreadyClosedException(
                    "A closed complaint can never be reopened"
                )

            if complaint.status != S.RESOLVED:
                raise ReopeningNotAllowedException(
                    "Only a RESOLVED complaint can be reopened "
                    f"(current status: {complaint.status.value})"
                )

            now = datetime.now(timezone.utc)
            resolved_at = self._latest_resolved_at(complaint)

            if resolved_at is None or now - resolved_at > timedelta(
                days=self.REOPEN_PERIOD_DAYS
            ):
                raise ReopeningNotAllowedException(
                    "The reopening period of "
                    f"{self.REOPEN_PERIOD_DAYS} days has expired"
                )

            StatusTransitionValidator.validate_transition(
                complaint.status,
                S.REOPENED,
                via_status_endpoint=False
            )

            previous = complaint.status
            snapshot = self._snapshot(complaint)

            complaint.status = S.REOPENED
            complaint.reopened_at = now
            complaint.updated_at = now

            agent_id = complaint.assigned_agent_id
            remove_agent = False

            if agent_id is not None and self.agent_repository is not None:
                agent = self.agent_repository.find_by_id(agent_id)
                remove_agent = agent is None or not agent.is_active

            if remove_agent:
                complaint.assigned_agent_id = None

            history_snapshot = list(self.history_repository.records)

            try:
                self._persist(
                    complaint,
                    snapshot,
                    previous,
                    actor,
                    now,
                    reason=reason
                )

                if remove_agent:
                    self.history_repository.save(ComplaintHistory(
                        id=str(uuid.uuid4()),
                        complaint_id=complaint.id,
                        change_type=HistoryChangeType.ASSIGNMENT,
                        previous_value=agent_id,
                        new_value=None,
                        actor_user_id=actor.user_id,
                        created_at=now,
                    ))

            except Exception:
                self._restore(complaint, snapshot)
                self.complaint_repository.update(complaint)

                self.history_repository.records[:] = history_snapshot

                raise

            if remove_agent:
                self.event_publisher.publish(ComplaintUnassignedEvent(
                    complaint_id=complaint.id,
                    previous_agent_id=agent_id,
                    actor_user_id=actor.user_id,
                    created_at=now,
                ))

            self.event_publisher.publish(ComplaintReopenedEvent(
                complaint_id=complaint.id,
                actor_user_id=actor.user_id,
                reason=reason,
                created_at=now,
            ))

            return complaint

    def close(self, actor, complaint_id):

        if actor.role != UserRole.ADMIN:
            raise ComplaintAccessDeniedException(
                "Only an admin can close a complaint"
            )

        with self._lock:
            complaint = self._get_complaint(complaint_id)

            StatusTransitionValidator.validate_transition(
                complaint.status,
                S.CLOSED,
                via_status_endpoint=False
            )

            previous = complaint.status
            snapshot = self._snapshot(complaint)
            now = datetime.now(timezone.utc)

            complaint.status = S.CLOSED
            complaint.closed_at = now
            complaint.updated_at = now

            self._persist(
                complaint,
                snapshot,
                previous,
                actor,
                now
            )

            self.event_publisher.publish(ComplaintStatusChangedEvent(
                complaint_id=complaint.id,
                previous_status=previous.value,
                new_status=S.CLOSED.value,
                actor_user_id=actor.user_id,
                reason=None,
                created_at=now,
            ))

            return complaint
