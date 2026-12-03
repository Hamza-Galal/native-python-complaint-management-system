from exceptions.application_exception import ApplicationException


class AgentNotFoundException(ApplicationException):

    def __init__(self, message="Agent not found"):
        super().__init__(message, 404, "Not Found")
