from exceptions.application_exception import ApplicationException


class AgentAccessDeniedException(ApplicationException):

    def __init__(self, message="You cannot access this agent"):
        super().__init__(message, 403, "Forbidden")
