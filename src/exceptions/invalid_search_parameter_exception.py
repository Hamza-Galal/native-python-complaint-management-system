
from exceptions.application_exception import ApplicationException


class InvalidSearchParameterException(ApplicationException):

    def __init__(self, message="Invalid search parameter"):
        super().__init__(message, 400, "Bad Request")
