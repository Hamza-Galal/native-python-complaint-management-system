from exceptions.application_exception import ApplicationException


class NotificationNotFoundException(ApplicationException):

    def __init__(self, message="Notification not found"):
        super().__init__(message, 404, "Not Found")
