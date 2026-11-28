from exceptions.application_exception import ApplicationException


class InvalidComplaintDataException(ApplicationException):

    def __init__(self, message="Invalid complaint data"):
        super().__init__(
            message,
            400,
            "Bad Request"
        )