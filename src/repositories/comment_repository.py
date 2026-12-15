from abc import ABC, abstractmethod

from models.complaint_comment import ComplaintComment


class CommentRepository(ABC):

    @abstractmethod
    def save(self, comment: ComplaintComment) -> ComplaintComment:
        pass

    @abstractmethod
    def find_by_complaint_id(self, complaint_id: str) -> list[ComplaintComment]:
        pass
