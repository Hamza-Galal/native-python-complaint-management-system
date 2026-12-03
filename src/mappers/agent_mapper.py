from dtos.Request.create_agent_request import CreateAgentRequest
from dtos.Request.update_agent_request import UpdateAgentRequest
from dtos.Request.assign_complaint_request import AssignComplaintRequest
from dtos.Response.agent_response import AgentResponse


class AgentMapper:

    @staticmethod
    def to_response(agent) -> AgentResponse:
        return AgentResponse(
            id=agent.id,
            user_id=agent.user_id,
            name=agent.name,
            email=agent.email,
            active=agent.is_active,
            created_at=agent.created_at.isoformat(),
            updated_at=agent.updated_at.isoformat(),
        )

    @staticmethod
    def from_create_dict(data: dict) -> CreateAgentRequest:
        return CreateAgentRequest(
            name=data.get("name"),
            email=data.get("email"),
            password=data.get("password"),
        )

    @staticmethod
    def from_update_dict(data: dict) -> UpdateAgentRequest:
        # Only the name can be changed.
        return UpdateAgentRequest(name=data.get("name"))

    @staticmethod
    def from_assign_dict(data: dict) -> AssignComplaintRequest:
        return AssignComplaintRequest(agent_id=data.get("agentId"))
