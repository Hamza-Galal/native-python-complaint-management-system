from exceptions.application_exception import ApplicationException


class EventPublishingException(ApplicationException):

    def __init__(self, message="Event listener failed"):
        super().__init__(message, 500, "Internal Server Error")
