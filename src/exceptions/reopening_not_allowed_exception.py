from exceptions.application_exception import ApplicationException


class ReopeningNotAllowedException(ApplicationException):

    def __init__(self, message="This complaint cannot be reopened"):
        super().__init__(message, 409, "Conflict")