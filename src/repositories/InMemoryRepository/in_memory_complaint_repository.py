
from models.complaint import Complaint
from repositories.complaint_repository import ComplaintRepository


class InMemoryComplaintRepository(ComplaintRepository):

    def __init__(self):
        self.complaints = {}

    def save(self, complaint: Complaint) -> Complaint:
        self.complaints[complaint.id] = complaint
        return complaint

    def find_by_id(self, complaint_id: str) -> Complaint | None:
        return self.complaints.get(complaint_id)

    def find_all(self) -> list[Complaint]:
        return list(self.complaints.values())

    def find_by_customer_id(self, customer_id: str) -> list[Complaint]:
        return [
            complaint
            for complaint in self.complaints.values()
            if complaint.customer_id == customer_id
        ]

    def update(self, complaint: Complaint) -> Complaint | None:
        if complaint.id not in self.complaints:
            return None

        self.complaints[complaint.id] = complaint
        return complaint

    def delete(self, complaint_id: str) -> bool:
        if complaint_id not in self.complaints:
            return False

        del self.complaints[complaint_id]
        return True
