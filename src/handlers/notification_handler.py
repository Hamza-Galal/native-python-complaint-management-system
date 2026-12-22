from handlers.auth_handler import AuthHandler
from mappers.notification_mapper import NotificationMapper


class NotificationHandler:

    def __init__(self, authentication_service, notification_service):
        self.authentication_service = authentication_service
        self.notification_service = notification_service

    def _authenticate(self, request):
        token = AuthHandler.get_bearer_token(request)
        return self.authentication_service.validate_token(token)

    def get_all(self, request):
        actor = self._authenticate(request)
        return 200, self.notification_service.get_my_notifications(
            actor, request.get("query_params", {})
        )

    def mark_read(self, request):
        actor = self._authenticate(request)
        notification = self.notification_service.mark_as_read(
            actor, request["path_params"]["notificationId"]
        )
        return 200, NotificationMapper.to_response(notification).to_dict()
