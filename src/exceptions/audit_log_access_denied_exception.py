from exceptions.application_exception import ApplicationException


class AuditLogAccessDeniedException(ApplicationException):

    def __init__(self, message="Only administrators can view audit logs"):
        super().__init__(message, 403, "Forbidden")
