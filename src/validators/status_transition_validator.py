
from models.Enums.complaint_status import ComplaintStatus
from models.Enums.status_groups import FINAL_STATUSES

from exceptions.validation_exception import ValidationException
from exceptions.invalid_complaint_status_exception import (
    InvalidComplaintStatusException
)
from exceptions.invalid_status_transition_exception import (
    InvalidStatusTransitionException
)
from exceptions.complaint_already_closed_exception import (
    ComplaintAlreadyClosedException
)


S = ComplaintStatus


class StatusTransitionValidator:

    ALLOWED_TRANSITIONS = {
        S.SUBMITTED: frozenset({
            S.UNDER_REVIEW,
            S.REJECTED
        }),

        S.UNDER_REVIEW: frozenset({
            S.IN_PROGRESS,
            S.REJECTED
        }),

        S.IN_PROGRESS: frozenset({
            S.UNDER_REVIEW,  # Added: allows returning after unassignment
            S.WAITING_FOR_CUSTOMER,
            S.RESOLVED,
            S.REJECTED
        }),

        S.WAITING_FOR_CUSTOMER: frozenset({
            S.IN_PROGRESS,
            S.REJECTED
        }),

        S.RESOLVED: frozenset({
            S.CLOSED,
            S.REOPENED
        }),

        S.REOPENED: frozenset({
            S.IN_PROGRESS,
            S.REJECTED
        }),

        S.CLOSED: frozenset(),

        S.REJECTED: frozenset(),
    }

    # PATCH /status may set only these statuses.
    # Other transitions use dedicated operations.
    STATUS_ENDPOINT_TARGETS = frozenset({
        S.UNDER_REVIEW,
        S.IN_PROGRESS,
        S.WAITING_FOR_CUSTOMER,
        S.UNDER_REVIEW,
        S.REJECTED,
    })

    REASON_REQUIRED_FOR = frozenset({
        S.REJECTED,
        S.WAITING_FOR_CUSTOMER
    })

    MAX_REASON_LENGTH = 500

    @staticmethod
    def parse_status(value) -> ComplaintStatus:
        if value is None:
            raise ValidationException("status is required")

        if not isinstance(value, str):
            raise InvalidComplaintStatusException(
                "status must be a string"
            )

        name = value.strip().upper()

        if not name:
            raise ValidationException("status is required")

        try:
            return ComplaintStatus(name)

        except ValueError:
            valid = ", ".join(s.value for s in ComplaintStatus)

            raise InvalidComplaintStatusException(
                f"Unknown status '{value.strip()}'. Valid statuses: {valid}"
            )

    @classmethod
    def validate_reason(cls, reason, target):
        if reason is not None and not isinstance(reason, str):
            raise ValidationException("reason must be a string")

        reason = reason.strip() if reason else None

        if not reason:
            reason = None

        if reason is None and target in cls.REASON_REQUIRED_FOR:
            raise ValidationException(
                f"reason is required when moving to {target.value}"
            )

        if reason is not None and len(reason) > cls.MAX_REASON_LENGTH:
            raise ValidationException(
                f"reason must not exceed {cls.MAX_REASON_LENGTH} characters"
            )

        return reason

    @classmethod
    def validate_request(cls, request):
        target = cls.parse_status(request.status)
        reason = cls.validate_reason(request.reason, target)

        return target, reason

    @classmethod
    def validate_transition(
        cls,
        current,
        target,
        via_status_endpoint=True
    ):
        if current in FINAL_STATUSES:
            raise ComplaintAlreadyClosedException(
                f"Complaint is {current.value} and can no longer change"
            )

        if current == target:
            raise InvalidStatusTransitionException(
                f"Complaint is already {current.value}"
            )

        if target not in cls.ALLOWED_TRANSITIONS[current]:
            raise InvalidStatusTransitionException(
                f"Cannot move a complaint from {current.value} "
                f"to {target.value}"
            )

        if (
            via_status_endpoint
            and target not in cls.STATUS_ENDPOINT_TARGETS
        ):
            raise InvalidStatusTransitionException(
                f"{target.value} cannot be set through the status endpoint; "
                "use the dedicated resolve / reopen / close operation"
            )
