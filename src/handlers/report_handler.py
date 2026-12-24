from handlers.auth_handler import AuthHandler


class ReportHandler:

    def __init__(self, authentication_service, report_service):
        self.authentication_service = authentication_service
        self.report_service = report_service

    def _authenticate(self, request):
        token = AuthHandler.get_bearer_token(request)
        return self.authentication_service.validate_token(token)

    def get_summary(self, request):
        actor = self._authenticate(request)
        return 200, self.report_service.get_summary(actor).to_dict()

    def get_by_priority(self, request):
        actor = self._authenticate(request)
        reports = self.report_service.get_by_priority(actor)
        return 200, [report.to_dict() for report in reports]

    def get_by_category(self, request):
        actor = self._authenticate(request)
        reports = self.report_service.get_by_category(actor)
        return 200, [report.to_dict() for report in reports]

    def get_agent_performance(self, request):
        actor = self._authenticate(request)
        reports = self.report_service.get_agent_performance(actor)
        return 200, [report.to_dict() for report in reports]

    def get_by_date_range(self, request):
        actor = self._authenticate(request)
        report = self.report_service.get_by_date_range(
            actor, request.get("query_params", {})
        )
        return 200, report.to_dict()