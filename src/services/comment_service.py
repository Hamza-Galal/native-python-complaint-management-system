
import threading
import uuid
from datetime import datetime, timezone

from models.Enums.user_role import UserRole
from models.Enums.complaint_status import ComplaintStatus
from models.Enums.comment_type import CommentType
from models.complaint_comment import ComplaintComment

from exceptions.complaint_not_found_exception import ComplaintNotFoundException
from exceptions.complaint_already_closed_exception import ComplaintAlreadyClosedException
from exceptions.comment_access_denied_exception import CommentAccessDeniedException
from exceptions.internal_note_access_denied_exception import InternalNoteAccessDeniedException

from services.authorization_service import AuthorizationService
from validators.comment_validator import CommentValidator

from events.new_comment_event import NewCommentEvent


class CommentService:

    def __init__(
        self,
        comment_repository,
        complaint_repository,
        event_publisher,
        lock=None,
        workflow_service=None
    ):
        self.comment_repository = comment_repository
        self.complaint_repository = complaint_repository
        self.event_publisher = event_publisher
        self.workflow_service = workflow_service
        self._lock = lock if lock is not None else threading.RLock()

    def _get_complaint(self, complaint_id):

        complaint = self.complaint_repository.find_by_id(
            complaint_id
        )

        if complaint is None:
            raise ComplaintNotFoundException()

        return complaint

    def _validate_complaint_status(self, complaint):

        if complaint.status in (
            ComplaintStatus.CLOSED,
            ComplaintStatus.REJECTED
        ):
            raise ComplaintAlreadyClosedException()

    def _authorize_create(self, actor, complaint, comment_type):

        if actor.role == UserRole.CUSTOMER:

            if comment_type == CommentType.INTERNAL:
                raise InternalNoteAccessDeniedException()

            if actor.customer_id != complaint.customer_id:
                raise CommentAccessDeniedException()

        elif actor.role == UserRole.AGENT:

            if actor.agent_id != complaint.assigned_agent_id:
                raise CommentAccessDeniedException()

        elif actor.role != UserRole.ADMIN:

            raise CommentAccessDeniedException()

    def create(self, actor, complaint_id, request):

        with self._lock:

            complaint = self._get_complaint(complaint_id)

            self._authorize_create(
                actor,
                complaint,
                request.type
            )

            self._validate_complaint_status(complaint)

            content = CommentValidator.validate(
                request.content
            )

            now = datetime.now(timezone.utc)

            comment = ComplaintComment(
                id=str(uuid.uuid4()),
                complaint_id=complaint.id,
                author_user_id=actor.user_id,
                content=content,
                type=request.type,
                created_at=now
            )

            # Save repository states for rollback.
            comments_snapshot = dict(
                self.comment_repository.comments
            )

            history_snapshot = None
            if self.workflow_service is not None:
                history_snapshot = list(
                    self.workflow_service.history_repository.records
                )

            complaint_snapshot = (
                complaint.status,
                complaint.updated_at,
                complaint.first_response_at
            )

            try:
                # Save the comment.
                saved_comment = self.comment_repository.save(
                    comment
                )

                # Record the first public response.
                if (
                    request.type == CommentType.PUBLIC
                    and actor.role in (UserRole.AGENT, UserRole.ADMIN)
                    and complaint.first_response_at is None
                ):
                    complaint.first_response_at = now
                    complaint.updated_at = now

                    self.complaint_repository.update(complaint)

                # Handle customer replies.
                elif (
                    request.type == CommentType.PUBLIC
                    and actor.role == UserRole.CUSTOMER
                    and complaint.status == ComplaintStatus.WAITING_FOR_CUSTOMER
                    and complaint.assigned_agent_id is not None
                    and self.workflow_service is not None
                ):
                    self.workflow_service.apply_transition(
                        actor,
                        complaint,
                        ComplaintStatus.IN_PROGRESS,
                        reason="Customer replied"
                    )

                else:
                    complaint.updated_at = now
                    self.complaint_repository.update(complaint)

            except Exception:
                # Restore complaint state.
                (
                    complaint.status,
                    complaint.updated_at,
                    complaint.first_response_at
                ) = complaint_snapshot

                self.complaint_repository.update(complaint)

                # Remove the partially saved comment.
                self.comment_repository.comments.clear()
                self.comment_repository.comments.update(
                    comments_snapshot
                )

                # Restore status history.
                if history_snapshot is not None:
                    self.workflow_service.history_repository.records[:] = (
                        history_snapshot
                    )

                raise

            # Publish the new comment event after successful persistence.
            event = NewCommentEvent(
                comment_id=saved_comment.id,
                complaint_id=complaint.id,
                author_user_id=actor.user_id,
                is_internal=request.type == CommentType.INTERNAL,
                created_at=now
            )

            self.event_publisher.publish(event)

            return saved_comment
    def get_by_complaint_id(self, actor, complaint_id):

        complaint = self._get_complaint(complaint_id)

        if not AuthorizationService.can_view_complaint(
            actor,
            complaint
        ):
            raise CommentAccessDeniedException()

        comments = self.comment_repository.find_by_complaint_id(
            complaint_id
        )

        if actor.role == UserRole.CUSTOMER:
            comments = [
                comment
                for comment in comments
                if comment.type == CommentType.PUBLIC
            ]

        return sorted(
            comments,
            key=lambda comment: comment.created_at
        )
