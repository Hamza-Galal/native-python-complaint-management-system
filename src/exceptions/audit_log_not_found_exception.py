from exceptions.application_exception import ApplicationException


class AuditLogNotFoundException(ApplicationException):

    def __init__(self, message="Audit log not found"):
        super().__init__(message, 404, "Not Found")
