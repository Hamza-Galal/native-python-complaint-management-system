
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

    def find_by_status(self, status) -> list[Complaint]:
        return [
            complaint
            for complaint in self.complaints.values()
            if complaint.status == status
        ]

    def find_by_priority(self, priority) -> list[Complaint]:
        return [
            complaint
            for complaint in self.complaints.values()
            if complaint.priority == priority
        ]

    def find_by_category_id(self, category_id: str) -> list[Complaint]:
        return [
            complaint
            for complaint in self.complaints.values()
            if complaint.category_id == str(category_id)
        ]

    def find_by_assigned_agent_id(self, agent_id: str) -> list[Complaint]:
        return [
            complaint
            for complaint in self.complaints.values()
            if complaint.assigned_agent_id == agent_id
        ]

    def find_by_criteria(self, criteria) -> list[Complaint]:
        complaints = self.find_all()

        if criteria.status is not None:
            complaints = [
                complaint
                for complaint in complaints
                if complaint.status == criteria.status
            ]

        if criteria.priority is not None:
            complaints = [
                complaint
                for complaint in complaints
                if complaint.priority == criteria.priority
            ]

        if criteria.category_id is not None:
            complaints = [
                complaint
                for complaint in complaints
                if complaint.category_id == str(criteria.category_id)
            ]

        if criteria.search:
            search_text = criteria.search.casefold()

            complaints = [
                complaint
                for complaint in complaints
                if (
                    search_text in complaint.title.casefold()
                    or search_text in complaint.description.casefold()
                )
            ]

        return complaints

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
