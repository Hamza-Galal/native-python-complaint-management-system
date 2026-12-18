from models.Enums.complaint_priority import ComplaintPriority
from exceptions.invalid_priority_exception import InvalidPriorityException


class PriorityValidator:

    @staticmethod
    def parse_priority(value):
        if not isinstance(value, str) or not value.strip():
            raise InvalidPriorityException("priority must be a non-empty string")

        try:
            return ComplaintPriority(value.strip().upper())
        except ValueError:
            valid = ", ".join(item.value for item in ComplaintPriority)
            raise InvalidPriorityException(
                f"Invalid priority. Valid values: {valid}"
            )
