from abc import ABC, abstractmethod


class EscalationRepository(ABC):

    @abstractmethod
    def save(self, escalation):
        pass

    @abstractmethod
    def find_by_id(self, escalation_id):
        pass

    @abstractmethod
    def find_by_complaint_id(self, complaint_id):
        pass

    @abstractmethod
    def find_by_complaint_id_and_event_type(self, complaint_id, event_type):
        pass
