from exceptions.invalid_feedback_exception import InvalidFeedbackException


class FeedbackValidator:

    MIN_RATING = 1
    MAX_RATING = 5
    MAX_COMMENT_LENGTH = 1000

    @classmethod
    def validate_submit(cls, request):
        """Returns (rating, comment); comment is None when blank."""
        rating = request.rating

        # bool is a subclass of int in Python: reject True/False explicitly.
        if rating is None:
            raise InvalidFeedbackException("rating is required")
        if isinstance(rating, bool) or not isinstance(rating, int):
            raise InvalidFeedbackException("rating must be an integer")
        if not cls.MIN_RATING <= rating <= cls.MAX_RATING:
            raise InvalidFeedbackException(
                f"rating must be between {cls.MIN_RATING} "
                f"and {cls.MAX_RATING}"
            )

        comment = request.comment
        if comment is not None:
            if not isinstance(comment, str):
                raise InvalidFeedbackException("comment must be a string")
            comment = comment.strip()
            if len(comment) > cls.MAX_COMMENT_LENGTH:
                raise InvalidFeedbackException(
                    f"comment must not exceed "
                    f"{cls.MAX_COMMENT_LENGTH} characters"
                )
            if not comment:
                comment = None

        return rating, comment