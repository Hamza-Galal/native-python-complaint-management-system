from exceptions.application_exception import ApplicationException


class ReportAccessDeniedException(ApplicationException):

    def __init__(self, message="Only administrators can access reports"):
        super().__init__(message, 403, "Forbidden")