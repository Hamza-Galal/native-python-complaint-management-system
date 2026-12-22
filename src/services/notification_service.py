import uuid
from datetime import datetime, timezone

from models.notification import Notification
from exceptions.notification_not_found_exception import (
    NotificationNotFoundException
)
from exceptions.notification_access_denied_exception import (
    NotificationAccessDeniedException
)
from exceptions.invalid_search_parameter_exception import (
    InvalidSearchParameterException
)
from validators.pagination_validator import PaginationValidator
from utils.page_utils import paginate


class NotificationService:

    def __init__(self, notification_repository):
        self.notification_repository = notification_repository

    def create(
        self, recipient_user_id, type, message, complaint_id=None
    ) -> Notification:
        return self.notification_repository.save(Notification(
            id=str(uuid.uuid4()),
            recipient_user_id=recipient_user_id,
            type=type,
            message=message,
            complaint_id=complaint_id,
            read=False,
            created_at=datetime.now(timezone.utc),
        ))

    @staticmethod
    def _validate_unread(value):
        if value is None:
            return False
        if isinstance(value, str) and value.lower() in ("true", "false"):
            return value.lower() == "true"
        raise InvalidSearchParameterException(
            "unread must be true or false"
        )

    def get_my_notifications(self, actor, query_params) -> dict:
        unread_only = self._validate_unread(query_params.get("unread"))
        pagination = PaginationValidator.validate_pagination(query_params)

        items = self.notification_repository.find_by_recipient(actor.user_id)
        if unread_only:
            items = [n for n in items if not n.read]

        items = sorted(
            reversed(items), key=lambda n: n.created_at, reverse=True
        )

        from mappers.notification_mapper import NotificationMapper
        result = paginate(items, **pagination)
        result["content"] = [
            NotificationMapper.to_response(n).to_dict()
            for n in result["content"]
        ]
        return result

    def mark_as_read(self, actor, notification_id) -> Notification:
        notification = self.notification_repository.find_by_id(
            notification_id
        )
        if notification is None:
            raise NotificationNotFoundException()

        if notification.recipient_user_id != actor.user_id:
            raise NotificationAccessDeniedException()

        if not notification.read:
            notification.read = True
            self.notification_repository.update(notification)
        return notification
