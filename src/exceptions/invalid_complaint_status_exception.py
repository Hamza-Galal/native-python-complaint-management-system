from exceptions.application_exception import ApplicationException


class InvalidComplaintStatusException(ApplicationException):
    def __init__(self, message="Invalid complaint status"):
        super().__init__(message, 400, "Bad Request")