
from handlers.auth_handler import AuthHandler
from mappers.complaint_mapper import ComplaintMapper
from utils.json_utils import JSONUtils
from exceptions.invalid_complaint_data_exception import (
    InvalidComplaintDataException
)


class ComplaintHandler:

    def __init__(
        self,
        authentication_service,
        complaint_service,
        complaint_query_service
    ):
        self.authentication_service = authentication_service
        self.complaint_service = complaint_service
        self.complaint_query_service = complaint_query_service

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

    def create(self, request):
        actor = self._authenticate(request)

        create_request = ComplaintMapper.from_create_dict(
            self._body(request)
        )

        complaint = self.complaint_service.create(
            actor,
            create_request
        )

        return 201, ComplaintMapper.to_response(
            complaint
        ).to_dict()

    def get_all(self, request):
        actor = self._authenticate(request)

        result = self.complaint_query_service.search_complaints(
            actor,
            request.get("query_params", {})
        )

        result["content"] = [
            ComplaintMapper.to_response(complaint).to_dict()
            for complaint in result["content"]
        ]

        return 200, result

    def get_by_id(self, request):
        actor = self._authenticate(request)

        complaint = self.complaint_query_service.get_by_id(
            actor,
            request["path_params"]["complaintId"]
        )

        return 200, ComplaintMapper.to_response(
            complaint
        ).to_dict()

    def get_customer_complaints(self, request):
        actor = self._authenticate(request)

        result = self.complaint_query_service.search_complaints(
            actor,
            request.get("query_params", {}),
            customer_id=request["path_params"]["customerId"]
        )

        result["content"] = [
            ComplaintMapper.to_response(complaint).to_dict()
            for complaint in result["content"]
        ]

        return 200, result

    def get_agent_complaints(self, request):
        actor = self._authenticate(request)

        result = self.complaint_query_service.search_complaints(
            actor,
            request.get("query_params", {}),
            agent_id=request["path_params"]["agentId"]
        )

        result["content"] = [
            ComplaintMapper.to_response(complaint).to_dict()
            for complaint in result["content"]
        ]

        return 200, result
