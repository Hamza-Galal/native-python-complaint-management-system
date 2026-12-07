from exceptions.application_exception import ApplicationException


class StatusUpdateException(ApplicationException):
    def __init__(self, message="The complaint status could not be updated"):
        super().__init__(message, 500, "Internal Server Error")