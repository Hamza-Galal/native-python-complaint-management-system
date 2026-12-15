from dtos.Request.create_comment_request import CreateCommentRequest
from dtos.Response.comment_response import CommentResponse

from models.Enums.comment_type import CommentType

from exceptions.invalid_comment_exception import InvalidCommentException


class CommentMapper:

    @staticmethod
    def from_create_dict(data):
        raw_type = data.get("type", CommentType.PUBLIC.value)

        try:
            comment_type = CommentType(raw_type)
        except (ValueError, TypeError):
            raise InvalidCommentException("Invalid comment type")

        return CreateCommentRequest(
            content=data.get("content"),
            type=comment_type
        )

    @staticmethod
    def to_response(comment):
        return CommentResponse(
            id=comment.id,
            complaint_id=comment.complaint_id,
            author_user_id=comment.author_user_id,
            content=comment.content,
            type=comment.type.value,
            created_at=comment.created_at.isoformat()
        )
