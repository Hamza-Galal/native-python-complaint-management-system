from dataclasses import dataclass
from datetime import datetime


@dataclass
class NewCommentEvent:
    comment_id: str
    complaint_id: str
    author_user_id: str
    is_internal: bool
    created_at: datetime
