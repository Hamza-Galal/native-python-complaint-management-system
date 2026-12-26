import uuid
import threading

from models.escalation import Escalation
from events.complaint_escalated_event import ComplaintEscalatedEvent
from utils.sla_calculator import SlaCalculator
from exceptions.escalation_exception import EscalationException


class EscalationService:

    SLA_BREACH = "SLA_BREACH"

    def __init__(self, escalation_repository, event_publisher, lock=None):
        self.escalation_repository = escalation_repository
        self.event_publisher = event_publisher
        self._lock = lock or threading.RLock()

    def escalate_if_needed(self, complaint, deadline, now=None):

        now = now or SlaCalculator.utc_now()

        with self._lock:
            for existing in self.escalation_repository.find_by_complaint_id(
                complaint.id
            ):
                if (existing.event_type == self.SLA_BREACH
                        and existing.deadline == deadline):
                    return existing

            escalation = Escalation(
                id=str(uuid.uuid4()),
                complaint_id=complaint.id,
                event_type=self.SLA_BREACH,
                priority_at_escalation=complaint.priority.value,
                deadline=deadline,
                created_at=now,
            )

            try:
                self.escalation_repository.save(escalation)
            except Exception as exception:
                raise EscalationException() from exception

            self.event_publisher.publish(ComplaintEscalatedEvent(
                complaint_id=complaint.id,
                event_type=self.SLA_BREACH,
                priority_at_escalation=complaint.priority.value,
                deadline=deadline,
                created_at=now,
            ))

            return escalation
