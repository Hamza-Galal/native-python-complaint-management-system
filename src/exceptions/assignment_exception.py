from exceptions.application_exception import ApplicationException


class AssignmentException(ApplicationException):

    def __init__(self, message="Assignment operation is not allowed"):
        super().__init__(message, 409, "Conflict")
