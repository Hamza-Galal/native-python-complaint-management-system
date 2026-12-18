from datetime import datetime, timedelta, timezone

from models.Enums.complaint_priority import ComplaintPriority
from models.sla_policy import SlaPolicy
from validators.sla_policy_validator import SlaPolicyValidator
from exceptions.sla_calculation_exception import SlaCalculationException


class SlaCalculator:

    POLICIES = {
        ComplaintPriority.LOW: SlaPolicy(ComplaintPriority.LOW, 72),
        ComplaintPriority.MEDIUM: SlaPolicy(ComplaintPriority.MEDIUM, 48),
        ComplaintPriority.HIGH: SlaPolicy(ComplaintPriority.HIGH, 24),
        ComplaintPriority.URGENT: SlaPolicy(ComplaintPriority.URGENT, 4),
    }

    @staticmethod
    def utc_now():
        return datetime.now(timezone.utc)

    @classmethod
    def get_policy(cls, priority):
        try:
            policy = cls.POLICIES[priority]
            return SlaPolicyValidator.validate(policy)
        except (KeyError, TypeError) as exception:
            raise SlaCalculationException("Unknown priority for SLA calculation") from exception

    @classmethod
    def get_target_hours(cls, priority):
        return cls.get_policy(priority).target_hours

    @classmethod
    def calculate_deadline(cls, created_at, priority):
        if created_at is None or created_at.tzinfo is None:
            raise SlaCalculationException(
                "Complaint creation time must be timezone-aware"
            )

        target_hours = cls.get_target_hours(priority)
        return created_at + timedelta(hours=target_hours)

    @classmethod
    def calculate_hours_remaining(cls, deadline, now=None):
        if deadline is None or deadline.tzinfo is None:
            raise SlaCalculationException(
                "SLA deadline must be timezone-aware"
            )

        now = now or cls.utc_now()
        if now.tzinfo is None:
            raise SlaCalculationException("Current time must be timezone-aware")

        return (deadline - now).total_seconds() / 3600

    @classmethod
    def is_overdue(cls, deadline, now=None):
        return cls.calculate_hours_remaining(deadline, now) < 0
