from exceptions.invalid_sort_parameter_exception import InvalidSortParameterException
from models.Enums.complaint_status import ComplaintStatus
from models.Enums.complaint_priority import ComplaintPriority
from exceptions.invalid_search_parameter_exception import (
    InvalidSearchParameterException
)
from uuid import UUID

class ComplaintSearchValidator:

    VALID_SORT_FIELDS = {
        "createdAt",
        "updatedAt",
        "priority",
        "status",
        "title"
    }

    VALID_SORT_DIRECTIONS = {"ASC", "DESC"}

    @staticmethod
    def _validate_single_value(value, parameter_name):
        if not isinstance(value, str):
            raise InvalidSearchParameterException(
                f"Invalid value for '{parameter_name}'"
            )
        return value

    @classmethod
    def validate_status(cls, status):
        if status is None:
            return None

        status = cls._validate_single_value(status, "status")

        try:
            return ComplaintStatus[status.strip().upper()]
        except KeyError:
            raise InvalidSearchParameterException(
                "Invalid status. Use a valid uppercase complaint status."
            )

    @classmethod
    def validate_priority(cls, priority):
        if priority is None:
            return None

        priority = cls._validate_single_value(priority, "priority")

        try:
            return ComplaintPriority[priority]
        except KeyError:
            raise InvalidSearchParameterException(
                "Invalid priority. Use a valid uppercase complaint priority."
            )

    @classmethod
    def validate_category_id(cls, category_id):
        if category_id is None:
            return None

        category_id = cls._validate_single_value(
            category_id,
            "categoryId"
        )

        try:
            return str(UUID(category_id))
        except ValueError:
            raise InvalidSearchParameterException(
                "categoryId must be a valid UUID."
            )

    @classmethod
    def validate_search(cls, search):
        if search is None:
            return None

        if not isinstance(search, str):
            raise InvalidSearchParameterException(
                "Search must be a string."
            )

        search = search.strip()
        return search if search else None

    @classmethod
    def validate_sort_by(cls, sort_by):
        if sort_by is None:
            return "createdAt"

        if (
            not isinstance(sort_by, str)
            or sort_by not in cls.VALID_SORT_FIELDS
        ):
            raise InvalidSortParameterException("Invalid sortBy value.")

        return sort_by

    @classmethod
    def validate_sort_direction(cls, sort_direction):
        if sort_direction is None:
            return "DESC"

        if (
            not isinstance(sort_direction, str)
            or sort_direction not in cls.VALID_SORT_DIRECTIONS
        ):
            raise InvalidSortParameterException(
                "sortDirection must be ASC or DESC."
            )

        return sort_direction

    @classmethod
    def validate_criteria(cls, query_params):
        return {
            "status": cls.validate_status(
                query_params.get("status")
            ),
            "priority": cls.validate_priority(
                query_params.get("priority")
            ),
            "category_id": cls.validate_category_id(
                query_params.get("categoryId")
            ),
            "search": cls.validate_search(
                query_params.get("search")
            ),
            "sort_by": cls.validate_sort_by(
                query_params.get("sortBy")
            ),
            "sort_direction": cls.validate_sort_direction(
                query_params.get("sortDirection")
            )
        }
