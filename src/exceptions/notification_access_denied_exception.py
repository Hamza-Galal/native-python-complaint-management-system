from exceptions.application_exception import ApplicationException


class NotificationAccessDeniedException(ApplicationException):

    def __init__(self, message="You cannot access this notification"):
        super().__init__(message, 403, "Forbidden")
