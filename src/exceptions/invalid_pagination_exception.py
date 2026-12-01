
from exceptions.application_exception import ApplicationException


class InvalidPaginationException(ApplicationException):

    def __init__(self, message="Invalid pagination parameters"):
        super().__init__(message, 400, "Bad Request")
