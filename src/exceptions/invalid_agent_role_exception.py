from exceptions.application_exception import ApplicationException


class InvalidAgentRoleException(ApplicationException):

    def __init__(self, message="Selected user does not have the AGENT role"):
        super().__init__(message, 400, "Bad Request")
