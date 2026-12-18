from exceptions.application_exception import ApplicationException


class InvalidPriorityException(ApplicationException):
    def __init__(self, message="Invalid complaint priority"):
        super().__init__(message, 400, "Invalid Priority")
