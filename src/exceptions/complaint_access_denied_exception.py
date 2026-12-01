
from exceptions.application_exception import ApplicationException


class ComplaintAccessDeniedException(ApplicationException):

    def __init__(self, message="You cannot access this complaint"):
        super().__init__(message, 403, "Forbidden")
