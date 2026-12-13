from exceptions.application_exception import ApplicationException


class DuplicateFeedbackException(ApplicationException):

    def __init__(self, message="Feedback has already been submitted for this complaint"):
        super().__init__(message, 409, "Conflict")