
from exceptions.application_exception import ApplicationException


class ComplaintNotFoundException(ApplicationException):

    def __init__(self, message="Complaint not found"):
        super().__init__(message, 404, "Not Found")
