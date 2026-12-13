from exceptions.application_exception import ApplicationException


class FeedbackNotAllowedException(ApplicationException):

    def __init__(self, message="You are not allowed to submit feedback for this complaint"):
        super().__init__(message, 403, "Forbidden")