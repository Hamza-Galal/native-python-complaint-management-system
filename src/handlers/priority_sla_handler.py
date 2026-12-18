from handlers.auth_handler import AuthHandler
from utils.json_utils import JSONUtils

from exceptions.invalid_complaint_data_exception import InvalidComplaintDataException


class PrioritySlaHandler:

    def __init__(self, authentication_service, priority_service, sla_service):
        self.authentication_service = authentication_service
        self.priority_service = priority_service
        self.sla_service = sla_service

    def _authenticate(self, request):
        token = AuthHandler.get_bearer_token(request)
        return self.authentication_service.validate_token(token)

    @staticmethod
    def _body(request):
        data = JSONUtils.parse_request_body(request["body"])
        if not isinstance(data, dict):
            raise InvalidComplaintDataException(
                "Request body must be a JSON object"
            )
        return data

    def update_priority(self, request):
        actor = self._authenticate(request)
        data = self._body(request)

        complaint = self.priority_service.change_priority(
            actor,
            request["path_params"]["complaintId"],
            data.get("priority"),
            data.get("reason"),
        )

        from mappers.complaint_mapper import ComplaintMapper
        return 200, ComplaintMapper.to_response(complaint).to_dict()

    def get_sla(self, request):
        actor = self._authenticate(request)
        result = self.sla_service.get_sla(
            actor,
            request["path_params"]["complaintId"]
        )
        return 200, result

    def get_overdue(self, request):
        actor = self._authenticate(request)
        result = self.sla_service.get_overdue(
            actor,
            request.get("query_params", {})
        )
        return 200, result
