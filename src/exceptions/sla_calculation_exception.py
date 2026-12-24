from exceptions.application_exception import ApplicationException


class SlaCalculationException(ApplicationException):
    def __init__(self, message="Unable to calculate SLA"):
        super().__init__(message, 500, "Internal Server Error")
