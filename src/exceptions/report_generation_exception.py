from exceptions.application_exception import ApplicationException


class ReportGenerationException(ApplicationException):

    def __init__(self, message="Unable to generate the report"):
        super().__init__(message, 500, "Internal Server Error")