import threading

from datetime import datetime, timezone

from models.Enums.user_role import UserRole
from models.Enums.complaint_status import ComplaintStatus

from utils.sla_calculator import SlaCalculator
from validators.pagination_validator import PaginationValidator

from exceptions.complaint_not_found_exception import ComplaintNotFoundException
from exceptions.complaint_access_denied_exception import ComplaintAccessDeniedException


class SlaService:

    FINAL_STATUSES = {
        ComplaintStatus.RESOLVED,
        ComplaintStatus.CLOSED,
        ComplaintStatus.REJECTED,
    }

    def __init__(self, complaint_repository, authorization_service,
                 escalation_service, lock=None):
        self.complaint_repository = complaint_repository
        self.authorization_service = authorization_service
        self.escalation_service = escalation_service
        self._lock = lock or threading.RLock()
        
    def record_late_response(self, event):
        with self._lock:
            complaint = self.complaint_repository.find_by_id(event.complaint_id)
            if complaint is None or complaint.first_response_at != event.created_at:
                return
            deadline = SlaCalculator.calculate_deadline(
                complaint.created_at, complaint.priority
            )
            if complaint.first_response_at > deadline:
                self.escalation_service.escalate_if_needed(complaint, deadline)
    def get_sla(self, actor, complaint_id):

        with self._lock:
            complaint = self.complaint_repository.find_by_id(complaint_id)

            if complaint is None:
                raise ComplaintNotFoundException()

            if not self.authorization_service.can_manage_complaint(actor, complaint):
                raise ComplaintAccessDeniedException(
                    "Only the assigned agent or an admin can view this SLA"
                )

            now = SlaCalculator.utc_now()
            deadline = SlaCalculator.calculate_deadline(
                complaint.created_at,
                complaint.priority
            )

            responded = complaint.first_response_at is not None
            overdue = (
                not responded
                and complaint.status not in self.FINAL_STATUSES
                and now > deadline
            )

            if overdue:
                self.escalation_service.escalate_if_needed(
                    complaint, deadline, now
                )

            hours_remaining = (
                None if responded
                else SlaCalculator.calculate_hours_remaining(deadline, now)
            )

            return {
                "complaintId": complaint.id,
                "priority": complaint.priority.value,
                "targetHours": SlaCalculator.get_target_hours(complaint.priority),
                "deadline": deadline.isoformat(),
                "firstResponseAt": (
                    complaint.first_response_at.isoformat()
                    if complaint.first_response_at else None
                ),
                "responded": responded,
                "overdue": overdue,
                "hoursRemaining": hours_remaining,
            }

    def get_overdue(self, actor, query_params=None):

        if actor.role != UserRole.ADMIN:
            raise ComplaintAccessDeniedException(
                "Only admins can view overdue complaints"
            )

        query_params = query_params or {}
        pagination = PaginationValidator.validate_pagination(query_params)

        now = SlaCalculator.utc_now()
        overdue_complaints = []

        with self._lock:
            for complaint in self.complaint_repository.find_all():

                if complaint.status in self.FINAL_STATUSES:
                    continue

                if complaint.first_response_at is not None:
                    continue

                deadline = SlaCalculator.calculate_deadline(
                    complaint.created_at,
                    complaint.priority
                )

                if now > deadline:
                    overdue_complaints.append((complaint, deadline))

            overdue_complaints.sort(key=lambda item: item[1])

            for complaint, deadline in overdue_complaints:
                self.escalation_service.escalate_if_needed(
                    complaint, deadline, now
                )

        total_elements = len(overdue_complaints)
        page = pagination["page"]
        size = pagination["size"]
        start = page * size

        return {
            "content": [
                {
                    "complaintId": complaint.id,
                    "priority": complaint.priority.value,
                    "deadline": deadline.isoformat(),
                    "createdAt": complaint.created_at.isoformat(),
                    "status": complaint.status.value,
                }
                for complaint, deadline in overdue_complaints[start:start + size]
            ],
            "page": page,
            "size": size,
            "totalElements": total_elements,
            "totalPages": (
                (total_elements + size - 1) // size
            ),
        }
