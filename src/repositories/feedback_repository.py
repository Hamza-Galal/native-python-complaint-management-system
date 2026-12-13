from abc import ABC, abstractmethod

from models.feedback import Feedback


class FeedbackRepository(ABC):

    @abstractmethod
    def save(self, feedback: Feedback) -> Feedback:
        pass

    @abstractmethod
    def find_by_id(self, feedback_id: str) -> Feedback | None:
        pass

    @abstractmethod
    def find_by_complaint_id(self, complaint_id: str) -> Feedback | None:
        pass

    @abstractmethod
    def exists_by_complaint_id(self, complaint_id: str) -> bool:
        pass