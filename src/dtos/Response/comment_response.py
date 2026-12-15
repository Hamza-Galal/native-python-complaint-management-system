from dataclasses import dataclass
from datetime import datetime

from models.Enums.comment_type import CommentType


@dataclass
class CommentResponse:
    id: str
    complaint_id: str
    author_user_id: str
    content: str
    type: str
    created_at: str

    def to_dict(self):
        return {
            "id": self.id,
            "complaintId": self.complaint_id,
            "authorUserId": self.author_user_id,
            "content": self.content,
            "type": self.type,
            "createdAt": self.created_at
        }
