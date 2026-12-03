from exceptions.invalid_agent_data_exception import InvalidAgentDataException


class AgentValidator:

    NAME_MAX = 100

    @classmethod
    def validate_create(cls, request):
        """Check types and the name; email/password rules are enforced by
        AuthenticationService.create_user (same as registration)."""
        name = cls.validate_name(request.name)

        if not isinstance(request.email, str) or not request.email.strip():
            raise InvalidAgentDataException("Email is required")
        if not isinstance(request.password, str) or not request.password:
            raise InvalidAgentDataException("Password is required")

        return name, request.email, request.password

    @classmethod
    def validate_name(cls, name):
        if not isinstance(name, str) or not name.strip():
            raise InvalidAgentDataException("Name is required")
        name = name.strip()
        if len(name) > cls.NAME_MAX:
            raise InvalidAgentDataException(
                f"Name must be at most {cls.NAME_MAX} characters"
            )
        return name

    @staticmethod
    def validate_active(active):
        if not isinstance(active, bool):
            raise InvalidAgentDataException(
                "Field 'active' must be true or false"
            )
        return active
