from exceptions.application_exception import ApplicationException


class InvalidAgentDataException(ApplicationException):

    def __init__(self, message="Invalid agent data"):
        super().__init__(message, 400, "Bad Request")
