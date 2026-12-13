from exceptions.application_exception import ApplicationException


class InvalidResolutionException(ApplicationException):

    def __init__(self, message="Invalid resolution data"):
        super().__init__(message, 400, "Bad Request")