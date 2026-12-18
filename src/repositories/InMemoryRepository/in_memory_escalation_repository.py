import threading

from repositories.escalation_repository import EscalationRepository


class InMemoryEscalationRepository(EscalationRepository):

    def __init__(self, lock=None):
        self.escalations = {}
        self.lock = lock or threading.RLock()

    def save(self, escalation):
        with self.lock:
            self.escalations[escalation.id] = escalation
            return escalation

    def find_by_id(self, escalation_id):
        with self.lock:
            return self.escalations.get(escalation_id)

    def find_by_complaint_id(self, complaint_id):
        with self.lock:
            return [
                item for item in self.escalations.values()
                if item.complaint_id == complaint_id
            ]

    def find_by_complaint_id_and_event_type(self, complaint_id, event_type):
        with self.lock:
            return next(
                (
                    item for item in self.escalations.values()
                    if item.complaint_id == complaint_id
                    and item.event_type == event_type
                ),
                None
            )

    def find_all(self):
        with self.lock:
            return list(self.escalations.values())
