from exceptions.application_exception import ApplicationException


class InvalidSortParameterException(ApplicationException):

    def __init__(self, message="Invalid sort parameter"):
        super().__init__(message, 400, "Bad Request")