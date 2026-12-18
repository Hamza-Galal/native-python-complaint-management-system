import uuid
import threading

from datetime import datetime, timezone

from models.Enums.user_role import UserRole
from models.Enums.complaint_status import ComplaintStatus
from models.Enums.history_change_type import HistoryChangeType
from models.complaint_history import ComplaintHistory

from validators.priority_validator import PriorityValidator

from events.complaint_priority_changed_event import ComplaintPriorityChangedEvent

from exceptions.complaint_not_found_exception import ComplaintNotFoundException
from exceptions.complaint_access_denied_exception import ComplaintAccessDeniedException
from exceptions.priority_update_not_allowed_exception import PriorityUpdateNotAllowedException


class PriorityService:

    FINAL_STATUSES = {
        ComplaintStatus.RESOLVED,
        ComplaintStatus.CLOSED,
        ComplaintStatus.REJECTED,
    }

    def __init__(self, complaint_repository, history_repository,
                 authorization_service, event_publisher, lock=None):
        self.complaint_repository = complaint_repository
        self.history_repository = history_repository
        self.authorization_service = authorization_service
        self.event_publisher = event_publisher
        self._lock = lock or threading.RLock()

    def change_priority(self, actor, complaint_id, priority, reason=None):

        if actor.role == UserRole.CUSTOMER:
            raise ComplaintAccessDeniedException(
                "Customers cannot change complaint priority"
            )

        new_priority = PriorityValidator.parse_priority(priority)

        if reason is not None and not isinstance(reason, str):
            from exceptions.invalid_complaint_data_exception import InvalidComplaintDataException
            raise InvalidComplaintDataException("reason must be a string")

        reason = reason.strip() if reason else None

        if reason and len(reason) > 500:
            from exceptions.invalid_complaint_data_exception import InvalidComplaintDataException
            raise InvalidComplaintDataException("reason must not exceed 500 characters")

        with self._lock:
            complaint = self.complaint_repository.find_by_id(complaint_id)

            if complaint is None:
                raise ComplaintNotFoundException()

            if not self.authorization_service.can_manage_complaint(actor, complaint):
                raise ComplaintAccessDeniedException(
                    "Only the assigned agent or an admin can change priority"
                )

            if complaint.status in self.FINAL_STATUSES:
                raise PriorityUpdateNotAllowedException()

            previous_priority = complaint.priority

            if previous_priority == new_priority:
                return complaint

            now = datetime.now(timezone.utc)
            previous_updated_at = complaint.updated_at

            complaint.priority = new_priority
            complaint.updated_at = now

            try:
                if self.complaint_repository.update(complaint) is None:
                    raise ComplaintNotFoundException()

                self.history_repository.save(ComplaintHistory(
                    id=str(uuid.uuid4()),
                    complaint_id=complaint.id,
                    change_type=HistoryChangeType.PRIORITY,
                    previous_value=previous_priority.value,
                    new_value=new_priority.value,
                    actor_user_id=actor.user_id,
                    reason=reason,
                    created_at=now,
                ))

            except Exception:
                complaint.priority = previous_priority
                complaint.updated_at = previous_updated_at
                self.complaint_repository.update(complaint)
                raise

            self.event_publisher.publish(ComplaintPriorityChangedEvent(
                complaint_id=complaint.id,
                previous_priority=previous_priority.value,
                new_priority=new_priority.value,
                actor_user_id=actor.user_id,
                reason=reason,
                created_at=now,
            ))

            return complaint
