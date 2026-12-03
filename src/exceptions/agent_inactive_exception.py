from exceptions.application_exception import ApplicationException


class AgentInactiveException(ApplicationException):

    def __init__(self, message="Agent is inactive and cannot receive complaints"):
        super().__init__(message, 409, "Conflict")
