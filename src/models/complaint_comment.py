from dataclasses import dataclass
from datetime import datetime

from models.Enums.comment_type import CommentType


@dataclass
class ComplaintComment:
    id: str
    complaint_id: str
    author_user_id: str
    content: str
    type: CommentType
    created_at: datetime
