import re
import threading
from collections import Counter
from contextlib import contextmanager
from datetime import date, timezone

from dtos.Response.report_response import (
    ReportResponse,
    PriorityReportResponse,
    CategoryReportResponse,
    AgentPerformanceResponse,
)
from models.Enums.user_role import UserRole
from models.Enums.complaint_status import ComplaintStatus
from models.Enums.complaint_priority import ComplaintPriority
from models.Enums.status_groups import ACTIVE_STATUSES
from exceptions.application_exception import ApplicationException
from exceptions.report_access_denied_exception import (
    ReportAccessDeniedException
)
from exceptions.invalid_report_parameter_exception import (
    InvalidReportParameterException
)
from exceptions.invalid_date_range_exception import InvalidDateRangeException
from exceptions.report_generation_exception import ReportGenerationException


class ReportService:

    DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

    STATUS_KEYS = {
        ComplaintStatus.SUBMITTED: "submitted",
        ComplaintStatus.UNDER_REVIEW: "underReview",
        ComplaintStatus.IN_PROGRESS: "inProgress",
        ComplaintStatus.WAITING_FOR_CUSTOMER: "waitingForCustomer",
        ComplaintStatus.RESOLVED: "resolved",
        ComplaintStatus.REOPENED: "reopened",
        ComplaintStatus.CLOSED: "closed",
        ComplaintStatus.REJECTED: "rejected",
    }

    def __init__(self, complaint_repository, feedback_repository,
                 agent_repository, category_repository, lock=None):
        self.complaint_repository = complaint_repository
        self.feedback_repository = feedback_repository
        self.agent_repository = agent_repository
        self.category_repository = category_repository
        self._lock = lock if lock is not None else threading.RLock()

    def get_summary(self, actor) -> ReportResponse:
        self._require_admin(actor)

        with self._generating():
            return self._status_report(self.complaint_repository.find_all())

    def get_by_priority(self, actor) -> list[PriorityReportResponse]:
        self._require_admin(actor)

        with self._generating():
            counts = Counter(
                c.priority for c in self.complaint_repository.find_all()
            )
            return [
                PriorityReportResponse(priority.value, counts[priority])
                for priority in ComplaintPriority
            ]

    def get_by_category(self, actor) -> list[CategoryReportResponse]:
        self._require_admin(actor)

        with self._generating():
            counts = Counter(
                c.category_id for c in self.complaint_repository.find_all()
            )
            return [
                CategoryReportResponse(
                    category.id, category.name, counts[category.id]
                )
                for category in self.category_repository.find_all()
            ]

    def get_agent_performance(self, actor) -> list[AgentPerformanceResponse]:
        self._require_admin(actor)

        with self._generating():
            return [
                self._agent_report(agent)
                for agent in self.agent_repository.find_all()
            ]

    def get_by_date_range(self, actor, query_params) -> ReportResponse:
        self._require_admin(actor)

        date_from = self._parse_date(query_params, "from")
        date_to = self._parse_date(query_params, "to")

        if date_from > date_to:
            raise InvalidDateRangeException()

        with self._generating():
            # Inclusive on both ends, compared as UTC calendar dates.
            complaints = [
                c for c in self.complaint_repository.find_all()
                if date_from
                <= c.created_at.astimezone(timezone.utc).date()
                <= date_to
            ]
            report = self._status_report(complaints)
            report.date_from = date_from.isoformat()
            report.date_to = date_to.isoformat()
            return report

    @staticmethod
    def _require_admin(actor):
        if actor.role != UserRole.ADMIN:
            raise ReportAccessDeniedException()

    @contextmanager
    def _generating(self):
        """Read a consistent snapshot and wrap unexpected errors."""
        try:
            with self._lock:
                yield
        except ApplicationException:
            raise
        except Exception as exception:
            raise ReportGenerationException() from exception

    def _status_report(self, complaints) -> ReportResponse:
        counts = Counter(c.status for c in complaints)
        return ReportResponse(
            total_complaints=len(complaints),
            status_counts={
                key: counts[status]
                for status, key in self.STATUS_KEYS.items()
            },
        )

    def _agent_report(self, agent) -> AgentPerformanceResponse:
        assigned = self.complaint_repository.find_by_assigned_agent_id(
            agent.id
        )
        resolved = [
        c for c in assigned
        if c.resolved_at is not None
        and c.status in (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED)
            ]

        hours = [
            (c.resolved_at - c.created_at).total_seconds() / 3600
            for c in resolved
        ]

        feedbacks = (
            self.feedback_repository.find_by_complaint_id(c.id)
            for c in resolved
        )
        ratings = [f.rating for f in feedbacks if f is not None]

        return AgentPerformanceResponse(
            agent_id=agent.id,
            name=agent.name,
            active=agent.is_active,
            assigned_total=len(assigned),
            active_complaints=sum(
                c.status in ACTIVE_STATUSES for c in assigned
            ),
            resolved_count=len(resolved),
            average_resolution_hours=self._average(hours),
            average_rating=self._average(ratings),
        )

    @staticmethod
    def _average(values):
        if not values:
            return None
        return round(sum(values) / len(values), 2)

    def _parse_date(self, query_params, name) -> date:
        value = query_params.get(name)
        message = f"'{name}' is required in YYYY-MM-DD format"

        # A repeated parameter arrives as a list and is rejected too.
        if (not isinstance(value, str)
                or not self.DATE_PATTERN.fullmatch(value)):
            raise InvalidReportParameterException(message)

        try:
            return date.fromisoformat(value)
        except ValueError:
            raise InvalidReportParameterException(message)