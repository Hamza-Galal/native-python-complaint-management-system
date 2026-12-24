from exceptions.application_exception import ApplicationException


class InvalidDateRangeException(ApplicationException):

    def __init__(self, message="'from' date must not be after 'to' date"):
        super().__init__(message, 400, "Bad Request")