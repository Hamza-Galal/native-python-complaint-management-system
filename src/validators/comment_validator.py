from exceptions.invalid_comment_exception import InvalidCommentException


class CommentValidator:

    MAX_CONTENT_LENGTH = 2000

    @staticmethod
    def validate(content: str) -> str:
        if not isinstance(content, str):
            raise InvalidCommentException(
                "Comment content must be a string"
            )

        content = content.strip()

        if not content:
            raise InvalidCommentException(
                "Comment content is required"
            )

        if len(content) > CommentValidator.MAX_CONTENT_LENGTH:
            raise InvalidCommentException(
                "Comment content must not exceed 2000 characters"
            )

        return content
