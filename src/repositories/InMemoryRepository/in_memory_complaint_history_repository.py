import threading

from models.complaint_history import ComplaintHistory
from repositories.complaint_history_repository import ComplaintHistoryRepository


class InMemoryComplaintHistoryRepository(ComplaintHistoryRepository):

    def __init__(self):
        self.records = []
        self._lock = threading.RLock()

    def save(self, record: ComplaintHistory) -> ComplaintHistory:
        with self._lock:
            self.records.append(record)
            return record

    def find_by_complaint_id(self, complaint_id: str) -> list[ComplaintHistory]:
        # oldest first
        with self._lock:
            return [r for r in self.records if r.complaint_id == complaint_id]