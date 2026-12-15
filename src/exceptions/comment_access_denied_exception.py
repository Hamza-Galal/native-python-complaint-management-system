from exceptions.application_exception import ApplicationException


class CommentAccessDeniedException(ApplicationException):

    def __init__(self, message="You cannot access comments on this complaint"):
        super().__init__(message, 403, "Forbidden")
