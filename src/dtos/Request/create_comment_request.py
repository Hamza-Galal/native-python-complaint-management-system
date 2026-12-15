from dataclasses import dataclass

from models.Enums.comment_type import CommentType


@dataclass
class CreateCommentRequest:
    content: str
    type: CommentType = CommentType.PUBLIC