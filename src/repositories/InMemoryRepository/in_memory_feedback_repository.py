import threading

from models.feedback import Feedback
from repositories.feedback_repository import FeedbackRepository


class InMemoryFeedbackRepository(FeedbackRepository):

    def __init__(self):
        self.feedbacks = {}
        self._lock = threading.RLock()

    def save(self, feedback: Feedback) -> Feedback:
        with self._lock:
            self.feedbacks[feedback.id] = feedback
            return feedback

    def find_by_id(self, feedback_id: str) -> Feedback | None:
        with self._lock:
            return self.feedbacks.get(feedback_id)

    def find_by_complaint_id(self, complaint_id: str) -> Feedback | None:
        with self._lock:
            found = [f for f in self.feedbacks.values()
                     if f.complaint_id == complaint_id]
            return max(found, key=lambda f: f.created_at, default=None)

    def find_by_agent_id(self, agent_id: str) -> list[Feedback]:
        with self._lock:
            return [f for f in self.feedbacks.values()
                    if f.agent_id == agent_id]

    def exists_by_complaint_id(self, complaint_id: str) -> bool:
        return self.find_by_complaint_id(complaint_id) is not None