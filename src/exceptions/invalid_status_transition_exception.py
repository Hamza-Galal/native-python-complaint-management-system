from exceptions.application_exception import ApplicationException


class InvalidStatusTransitionException(ApplicationException):

    def __init__(self, message="This status change is not allowed"):
        super().__init__(message, 409, "Conflict")