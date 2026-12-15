import threading

from models.complaint_comment import ComplaintComment
from repositories.comment_repository import CommentRepository


class InMemoryCommentRepository(CommentRepository):

    def __init__(self, lock=None):
        self.comments = {}
        self.lock = lock or threading.RLock()

    def save(self, comment: ComplaintComment) -> ComplaintComment:
        with self.lock:
            self.comments[comment.id] = comment
            return comment

    def find_by_complaint_id(self, complaint_id: str) -> list[ComplaintComment]:
        with self.lock:
            return [
                comment
                for comment in self.comments.values()
                if comment.complaint_id == complaint_id
            ]
