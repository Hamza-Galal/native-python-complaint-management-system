from exceptions.application_exception import ApplicationException


class InternalNoteAccessDeniedException(ApplicationException):

    def __init__(self, message="You cannot create internal notes"):
        super().__init__(message, 403, "Forbidden")
