from exceptions.invalid_agent_data_exception import InvalidAgentDataException


class AssignmentValidator:

    @staticmethod
    def validate_assign(request):
        agent_id = request.agent_id
        if isinstance(agent_id, int) and not isinstance(agent_id, bool):
            agent_id = str(agent_id)
        if not isinstance(agent_id, str) or not agent_id.strip():
            raise InvalidAgentDataException("agentId is required")
        return agent_id.strip()
