from handlers.auth_handler import AuthHandler
from mappers.agent_mapper import AgentMapper
from mappers.complaint_mapper import ComplaintMapper
from utils.json_utils import JSONUtils
from exceptions.invalid_agent_data_exception import InvalidAgentDataException


class AssignmentHandler:

    def __init__(self, authentication_service, assignment_service):
        self.authentication_service = authentication_service
        self.assignment_service = assignment_service

    def _authenticate(self, request):
        token = AuthHandler.get_bearer_token(request)
        return self.authentication_service.validate_token(token)

    @staticmethod
    def _body(request):
        data = JSONUtils.parse_request_body(request["body"])
        if not isinstance(data, dict):
            raise InvalidAgentDataException(
                "Request body must be a JSON object"
            )
        return data

    def assign(self, request):
        actor = self._authenticate(request)
        assign_request = AgentMapper.from_assign_dict(self._body(request))
        complaint = self.assignment_service.assign(
            actor, request["path_params"]["complaintId"], assign_request
        )
        return 200, ComplaintMapper.to_response(complaint).to_dict()

    def unassign(self, request):
        actor = self._authenticate(request)
        complaint = self.assignment_service.unassign(
            actor, request["path_params"]["complaintId"]
        )
        return 200, ComplaintMapper.to_response(complaint).to_dict()
