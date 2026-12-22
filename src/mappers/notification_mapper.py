from dtos.Response.notification_response import NotificationResponse


class NotificationMapper:

    @staticmethod
    def to_response(notification) -> NotificationResponse:
        return NotificationResponse(
            id=notification.id,
            recipient_user_id=notification.recipient_user_id,
            type=notification.type.value,
            message=notification.message,
            complaint_id=notification.complaint_id,
            read=notification.read,
            created_at=notification.created_at.isoformat(),
        )
