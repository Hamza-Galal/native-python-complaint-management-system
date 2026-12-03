from handlers.auth_handler import AuthHandler
from mappers.agent_mapper import AgentMapper
from utils.json_utils import JSONUtils
from exceptions.invalid_agent_data_exception import InvalidAgentDataException


class AgentHandler:

    def __init__(self, authentication_service, agent_service):
        self.authentication_service = authentication_service
        self.agent_service = agent_service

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

    def create(self, request):
        actor = self._authenticate(request)
        create_request = AgentMapper.from_create_dict(self._body(request))
        agent = self.agent_service.create(actor, create_request)
        return 201, AgentMapper.to_response(agent).to_dict()

    def get_all(self, request):
        actor = self._authenticate(request)
        agents = self.agent_service.get_all(actor)
        return 200, [AgentMapper.to_response(a).to_dict() for a in agents]

    def get_by_id(self, request):
        actor = self._authenticate(request)
        agent = self.agent_service.get_by_id(
            actor, request["path_params"]["agentId"]
        )
        return 200, AgentMapper.to_response(agent).to_dict()

    def update(self, request):
        actor = self._authenticate(request)
        update_request = AgentMapper.from_update_dict(self._body(request))
        agent = self.agent_service.update(
            actor, request["path_params"]["agentId"], update_request
        )
        return 200, AgentMapper.to_response(agent).to_dict()

    def update_status(self, request):
        actor = self._authenticate(request)
        data = self._body(request)
        agent = self.agent_service.set_status(
            actor, request["path_params"]["agentId"], data.get("active")
        )
        return 200, AgentMapper.to_response(agent).to_dict()

    def get_workload(self, request):
        actor = self._authenticate(request)
        return 200, self.agent_service.get_workload(
            actor, request["path_params"]["agentId"]
        )
