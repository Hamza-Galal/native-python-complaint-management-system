from exceptions.application_exception import ApplicationException


class ComplaintNotResolvedException(ApplicationException):

    def __init__(self, message="Feedback can only be submitted for a resolved or closed complaint"):
        super().__init__(message, 409, "Conflict")