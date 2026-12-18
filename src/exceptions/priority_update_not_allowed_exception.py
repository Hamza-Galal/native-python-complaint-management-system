from exceptions.application_exception import ApplicationException


class PriorityUpdateNotAllowedException(ApplicationException):
    def __init__(self, message="Priority cannot be changed for this complaint"):
        super().__init__(message, 409, "Priority Update Not Allowed")
