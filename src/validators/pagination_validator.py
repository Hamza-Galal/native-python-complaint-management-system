
from exceptions.invalid_pagination_exception import (
    InvalidPaginationException
)


class PaginationValidator:

    DEFAULT_PAGE = 0
    DEFAULT_SIZE = 10
    MIN_SIZE = 1
    MAX_SIZE = 100

    @staticmethod
    def _parse_integer(value, parameter_name):
        if isinstance(value, bool):
            raise InvalidPaginationException(
                f"{parameter_name} must be an integer."
            )

        try:
            if not isinstance(value, str):
                raise ValueError

            if not value.isdigit():
                raise ValueError

            return int(value)

        except ValueError:
            raise InvalidPaginationException(
                f"{parameter_name} must be a non-negative integer."
            )

    @classmethod
    def validate_page(cls, page):
        if page is None:
            return cls.DEFAULT_PAGE

        return cls._parse_integer(page, "page")

    @classmethod
    def validate_size(cls, size):
        if size is None:
            return cls.DEFAULT_SIZE

        size = cls._parse_integer(size, "size")

        if not cls.MIN_SIZE <= size <= cls.MAX_SIZE:
            raise InvalidPaginationException(
                "size must be between 1 and 100."
            )

        return size

    @classmethod
    def validate_pagination(cls, query_params):
        return {
            "page": cls.validate_page(
                query_params.get("page")
            ),
            "size": cls.validate_size(
                query_params.get("size")
            )
        }
