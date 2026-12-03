from abc import ABC, abstractmethod

from models.complaint_history import ComplaintHistory


class ComplaintHistoryRepository(ABC):

    @abstractmethod
    def save(self, record: ComplaintHistory) -> ComplaintHistory:
        pass

    @abstractmethod
    def find_by_complaint_id(self, complaint_id: str) -> list[ComplaintHistory]:
        pass
