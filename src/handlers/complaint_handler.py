
from handlers.auth_handler import AuthHandler
from mappers.complaint_mapper import ComplaintMapper
from utils.json_utils import JSONUtils
from exceptions.invalid_complaint_data_exception import (
    InvalidComplaintDataException
)


class ComplaintHandler:

    def __init__(self, authentication_service, complaint_service):
        self.authentication_service = authentication_service
        self.complaint_service = complaint_service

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
