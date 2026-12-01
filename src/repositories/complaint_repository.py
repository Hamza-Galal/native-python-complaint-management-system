
from abc import ABC, abstractmethod

from models.complaint import Complaint


class ComplaintRepository(ABC):

    @abstractmethod
    def save(self, complaint: Complaint) -> Complaint:
        pass

    @abstractmethod
    def find_by_id(self, complaint_id: str) -> Complaint | None:
        pass

    @abstractmethod
    def find_all(self) -> list[Complaint]:
        pass

    @abstractmethod
    def find_by_customer_id(self, customer_id: str) -> list[Complaint]:
        pass

    @abstractmethod
    def find_by_status(self, status) -> list[Complaint]:
        pass

    @abstractmethod
    def find_by_priority(self, priority) -> list[Complaint]:
        pass

    @abstractmethod
    def find_by_category_id(self, category_id: str) -> list[Complaint]:
        pass

    @abstractmethod
    def find_by_assigned_agent_id(self, agent_id: str) -> list[Complaint]:
        pass

    @abstractmethod
    def find_by_criteria(self, criteria) -> list[Complaint]:
        pass

    @abstractmethod
    def update(self, complaint: Complaint) -> Complaint | None:
        pass

    @abstractmethod
    def delete(self, complaint_id: str) -> bool:
        pass
