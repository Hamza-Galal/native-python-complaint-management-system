import threading

from models.complaint import Complaint
from repositories.complaint_repository import ComplaintRepository


class InMemoryComplaintRepository(ComplaintRepository):

    def __init__(self):
        self.complaints = {}
        self._lock = threading.RLock()

    def save(self, complaint: Complaint) -> Complaint:
        with self._lock:
            self.complaints[complaint.id] = complaint
            return complaint

    def find_by_id(self, complaint_id: str) -> Complaint | None:
        with self._lock:
            return self.complaints.get(complaint_id)

    def find_all(self) -> list[Complaint]:
        with self._lock:
            return list(self.complaints.values())

    def find_by_customer_id(self, customer_id: str) -> list[Complaint]:
        with self._lock:
            return [c for c in self.complaints.values()
                    if c.customer_id == customer_id]

    def find_by_status(self, status) -> list[Complaint]:
        with self._lock:
            return [c for c in self.complaints.values()
                    if c.status == status]

    def find_by_criteria(self, criteria) -> list[Complaint]:
        with self._lock:
            complaints = list(self.complaints.values())

        if criteria.status is not None:
            complaints = [c for c in complaints if c.status == criteria.status]

        if criteria.priority is not None:
            complaints = [c for c in complaints if c.priority == criteria.priority]

        if criteria.category_id is not None:
            complaints = [
                c for c in complaints
                if c.category_id == str(criteria.category_id)
            ]

        if criteria.search:
            search_text = criteria.search.casefold()
            complaints = [
                c for c in complaints
                if search_text in c.title.casefold()
                or search_text in c.description.casefold()
            ]

        return complaints

    def find_by_priority(self, priority) -> list[Complaint]:
        with self._lock:
            return [c for c in self.complaints.values()
                    if c.priority == priority]

    def find_by_category_id(self, category_id: str) -> list[Complaint]:
        with self._lock:
            return [c for c in self.complaints.values()
                    if c.category_id == str(category_id)]

    def find_by_assigned_agent_id(self, agent_id: str) -> list[Complaint]:
        with self._lock:
            return [c for c in self.complaints.values()
                    if c.assigned_agent_id == agent_id]

    def update(self, complaint: Complaint) -> Complaint | None:
        with self._lock:
            if complaint.id not in self.complaints:
                return None
            self.complaints[complaint.id] = complaint
            return complaint

    def delete(self, complaint_id: str) -> bool:
        with self._lock:
            if complaint_id not in self.complaints:
                return False
            del self.complaints[complaint_id]
            return True