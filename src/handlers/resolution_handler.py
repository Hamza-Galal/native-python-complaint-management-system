from handlers.auth_handler import AuthHandler
from mappers.complaint_mapper import ComplaintMapper
from mappers.resolution_mapper import ResolutionMapper
from utils.json_utils import JSONUtils
from exceptions.invalid_resolution_exception import InvalidResolutionException
from exceptions.validation_exception import ValidationException


class ResolutionHandler:

    def __init__(self, authentication_service, resolution_service):
        self.authentication_service = authentication_service
        self.resolution_service = resolution_service

    def _authenticate(self, request):
        token = AuthHandler.get_bearer_token(request)
        return self.authentication_service.validate_token(token)

    @staticmethod
    def _body(request, exception_class):
        data = JSONUtils.parse_request_body(request["body"])
        if not isinstance(data, dict):
            raise exception_class("Request body must be a JSON object")
        return data

    def resolve(self, request):
        actor = self._authenticate(request)
        resolve_request = ResolutionMapper.from_resolve_dict(
            self._body(request, InvalidResolutionException)
        )
        complaint = self.resolution_service.resolve(
            actor, request["path_params"]["complaintId"], resolve_request
        )
        return 200, ComplaintMapper.to_response(complaint).to_dict()

    def reopen(self, request):
        actor = self._authenticate(request)
        reopen_request = ResolutionMapper.from_reopen_dict(
            self._body(request, ValidationException)
        )
        complaint = self.resolution_service.reopen(
            actor, request["path_params"]["complaintId"], reopen_request
        )
        return 200, ComplaintMapper.to_response(complaint).to_dict()

    def close(self, request):
        # No request body is needed to close a complaint.
        actor = self._authenticate(request)
        complaint = self.resolution_service.close(
            actor, request["path_params"]["complaintId"]
        )
        return 200, ComplaintMapper.to_response(complaint).to_dict()