from exceptions.application_exception import ApplicationException


class ComplaintAlreadyClosedException(ApplicationException):

    def __init__(self, message="Complaint is already closed or rejected"):
        super().__init__(message, 409, "Conflict")
