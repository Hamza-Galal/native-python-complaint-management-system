from exceptions.application_exception import ApplicationException


class InvalidFeedbackException(ApplicationException):

    def __init__(self, message="Invalid feedback data"):
        super().__init__(message, 400, "Bad Request")