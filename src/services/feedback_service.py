import uuid
import threading
from datetime import datetime, timezone

from models.Enums.user_role import UserRole
from models.Enums.complaint_status import ComplaintStatus
from models.feedback import Feedback
from events.audit_event import AuditEvent
from exceptions.complaint_not_found_exception import ComplaintNotFoundException
from exceptions.feedback_not_allowed_exception import (
    FeedbackNotAllowedException
)
from exceptions.complaint_not_resolved_exception import (
    ComplaintNotResolvedException
)
from exceptions.duplicate_feedback_exception import DuplicateFeedbackException
from validators.feedback_validator import FeedbackValidator


class FeedbackService:

    FEEDBACK_STATUSES = frozenset({
        ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED
    })

    def __init__(self, complaint_repository, feedback_repository,
                 audit_event_repository=None, lock=None):
        self.complaint_repository = complaint_repository
        self.feedback_repository = feedback_repository
        self.audit_event_repository = audit_event_repository
        self._lock = lock if lock is not None else threading.RLock()

    def _audit(self, event_type, user_id, details):
        if self.audit_event_repository is None:
            return
        self.audit_event_repository.save(AuditEvent(
            event_type=event_type,
            user_id=user_id,
            created_at=datetime.now(timezone.utc),
            details=details,
        ))

    # ------------------------------------------ POST /complaints/{id}/feedback
    def submit_feedback(self, actor, complaint_id, request):
        # Only customers give feedback (ADMIN / AGENT -> 403).
        if actor.role != UserRole.CUSTOMER:
            raise FeedbackNotAllowedException(
                "Only the customer who owns the complaint can submit "
                "feedback"
            )

        with self._lock:
            complaint = self.complaint_repository.find_by_id(complaint_id)
            if complaint is None:
                raise ComplaintNotFoundException()

            if (actor.customer_id is None
                    or actor.customer_id != complaint.customer_id):
                raise FeedbackNotAllowedException(
                    "You can only submit feedback for your own complaints"
                )

            rating, comment = FeedbackValidator.validate_submit(request)

            if complaint.status not in self.FEEDBACK_STATUSES:
                raise ComplaintNotResolvedException(
                    "Feedback can only be submitted for a RESOLVED or "
                    f"CLOSED complaint (current status: "
                    f"{complaint.status.value})"
                )

            latest = self.feedback_repository.find_by_complaint_id(complaint.id)
            if latest is not None and latest.created_at >= complaint.resolved_at:
                raise DuplicateFeedbackException()
            
            feedback = self.feedback_repository.save(Feedback(
                id=str(uuid.uuid4()),
                complaint_id=complaint.id,
                customer_id=actor.customer_id,
                rating=rating,
                comment=comment,
                created_at=datetime.now(timezone.utc),
            ))

            self._audit("FEEDBACK_SUBMITTED", actor.user_id, {
                "feedbackId": feedback.id,
                "complaintId": complaint.id,
                "rating": feedback.rating,
            })
            return feedback