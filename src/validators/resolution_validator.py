from exceptions.invalid_resolution_exception import InvalidResolutionException
from exceptions.validation_exception import ValidationException


class ResolutionValidator:

    MAX_DETAILS_LENGTH = 2000
    MAX_REASON_LENGTH = 500

    @classmethod
    def validate_resolve(cls, request) -> str:
        details = request.resolution_details
        if details is None:
            raise InvalidResolutionException("resolutionDetails is required")
        if not isinstance(details, str):
            raise InvalidResolutionException(
                "resolutionDetails must be a string"
            )
        details = details.strip()
        if not details:
            raise InvalidResolutionException("resolutionDetails is required")
        if len(details) > cls.MAX_DETAILS_LENGTH:
            raise InvalidResolutionException(
                f"resolutionDetails must not exceed "
                f"{cls.MAX_DETAILS_LENGTH} characters"
            )
        return details

    @classmethod
    def validate_reopen(cls, request) -> str:
        reason = request.reason
        if reason is None:
            raise ValidationException("reason is required")
        if not isinstance(reason, str):
            raise ValidationException("reason must be a string")
        reason = reason.strip()
        if not reason:
            raise ValidationException("reason is required")
        if len(reason) > cls.MAX_REASON_LENGTH:
            raise ValidationException(
                f"reason must not exceed {cls.MAX_REASON_LENGTH} characters"
            )
        return reason