from exceptions.application_exception import ApplicationException


class InvalidCommentException(ApplicationException):

    def __init__(self, message="Invalid comment data"):
        super().__init__(message, 400, "Bad Request")
