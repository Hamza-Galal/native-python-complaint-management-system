from handlers.auth_handler import AuthHandler
from mappers.complaint_mapper import ComplaintMapper
from mappers.complaint_history_mapper import ComplaintHistoryMapper
from utils.json_utils import JSONUtils
from exceptions.invalid_complaint_data_exception import (
    InvalidComplaintDataException
)


class ComplaintWorkflowHandler:

    def __init__(self, authentication_service, workflow_service):
        self.authentication_service = authentication_service
        self.workflow_service = workflow_service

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

    def update_status(self, request):
        actor = self._authenticate(request)
        status_request = ComplaintHistoryMapper.from_status_dict(
            self._body(request)
        )
        complaint = self.workflow_service.change_status(
            actor, request["path_params"]["complaintId"], status_request
        )
        return 200, ComplaintMapper.to_response(complaint).to_dict()

    def get_history(self, request):
        actor = self._authenticate(request)
        records = self.workflow_service.get_history(
            actor, request["path_params"]["complaintId"]
        )
        return 200, [
            ComplaintHistoryMapper.to_response(r).to_dict() for r in records
        ]

    def update_priority(self, request):
        actor = self._authenticate(request)
        complaint = self.workflow_service.change_priority(
            actor,
            request["path_params"]["complaintId"],
            self._body(request).get("priority")
        )
        return 200, ComplaintMapper.to_response(complaint).to_dict()