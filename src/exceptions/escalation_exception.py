from exceptions.application_exception import ApplicationException


class EscalationException(ApplicationException):
    def __init__(self, message="Unable to process escalation"):
        super().__init__(message, 500, "Internal Server Error")
