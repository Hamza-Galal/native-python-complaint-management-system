from exceptions.application_exception import ApplicationException


class InvalidReportParameterException(ApplicationException):

    def __init__(self, message="Invalid report parameter"):
        super().__init__(message, 400, "Bad Request")