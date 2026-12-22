from handlers.auth_handler import AuthHandler


class AuditLogHandler:

    def __init__(self, authentication_service, audit_log_service):
        self.authentication_service = authentication_service
        self.audit_log_service = audit_log_service

    def _authenticate(self, request):
        token = AuthHandler.get_bearer_token(request)
        return self.authentication_service.validate_token(token)

    def get_all(self, request):
        actor = self._authenticate(request)
        return 200, self.audit_log_service.get_logs(
            actor, request.get("query_params", {})
        )
