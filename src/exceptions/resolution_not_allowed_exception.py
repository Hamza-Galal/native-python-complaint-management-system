from exceptions.application_exception import ApplicationException


class ResolutionNotAllowedException(ApplicationException):

    def __init__(self, message="This complaint cannot be resolved in its current status"):
        super().__init__(message, 409, "Conflict")