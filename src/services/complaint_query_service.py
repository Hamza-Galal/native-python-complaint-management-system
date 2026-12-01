
from math import ceil

from dtos.Request.complaint_search_criteria import ComplaintSearchCriteria
from exceptions.complaint_not_found_exception import ComplaintNotFoundException
from exceptions.complaint_access_denied_exception import ComplaintAccessDeniedException
from exceptions.customer_not_found_exception import CustomerNotFoundException
from exceptions.invalid_search_parameter_exception import InvalidSearchParameterException
from models.Enums.user_role import UserRole
from models.Enums.complaint_priority import ComplaintPriority
from models.Enums.complaint_status import ComplaintStatus
from validators.complaint_search_validator import ComplaintSearchValidator
from validators.pagination_validator import PaginationValidator
from services.authorization_service import AuthorizationService


class ComplaintQueryService:

    PRIORITY_ORDER = {
        ComplaintPriority.LOW: 1,
        ComplaintPriority.MEDIUM: 2,
        ComplaintPriority.HIGH: 3,
        ComplaintPriority.URGENT: 4
    }

    STATUS_ORDER = {
        status: index
        for index, status in enumerate(ComplaintStatus)
    }

    def __init__(
        self,
        complaint_repository,
        customer_repository,
        user_repository,
        authorization_service
    ):
        self.complaint_repository = complaint_repository
        self.customer_repository = customer_repository
        self.user_repository = user_repository
        self.authorization_service = authorization_service

    def _get_visible_complaints(self, actor):
        complaints = self.complaint_repository.find_all()

        return [
            complaint
            for complaint in complaints
            if self.authorization_service.can_view_complaint(
                actor,
                complaint
            )
        ]

    def _get_customer_complaints(self, actor, customer_id):
        customer = self.customer_repository.find_by_id(customer_id)

        if customer is None:
            raise CustomerNotFoundException()

        if actor.role == UserRole.ADMIN:
            pass
        elif actor.role == UserRole.CUSTOMER:
            if actor.customer_id != customer_id:
                raise ComplaintAccessDeniedException(
                    "You cannot access this customer's complaints."
                )
        else:
            raise ComplaintAccessDeniedException(
                "Agents cannot access customer complaint lists."
            )

        return self.complaint_repository.find_by_customer_id(customer_id)


    def _get_agent_complaints(self, actor, agent_id):
        if actor.role == UserRole.CUSTOMER:
            raise ComplaintAccessDeniedException(
                "Customers cannot access agent complaint lists."
            )

        if actor.role == UserRole.AGENT:
            if actor.agent_id != agent_id:
                raise ComplaintAccessDeniedException(
                    "You cannot access another agent's complaints."
                )

        elif actor.role != UserRole.ADMIN:
            raise ComplaintAccessDeniedException(
                "You do not have permission to access agent complaints."
            )

        agent_exists = any(
            user.is_active
            and user.role == UserRole.AGENT
            and user.agent_id == agent_id
            for user in self.user_repository.find_all()
        )

        if not agent_exists:
            raise ComplaintNotFoundException("Agent not found")

        return self.complaint_repository.find_by_assigned_agent_id(
            agent_id
        )


    def get_by_id(self, actor, complaint_id):
        complaint = self.complaint_repository.find_by_id(complaint_id)

        if complaint is None:
            raise ComplaintNotFoundException()

        if not self.authorization_service.can_view_complaint(
            actor,
            complaint
        ):
            raise ComplaintAccessDeniedException()

        return complaint

    def _apply_filters(self, complaints, criteria):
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
                if complaint.category_id == criteria.category_id
            ]

        if criteria.search is not None:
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

    def _sort_complaints(self, complaints, criteria):
        sort_fields = {
            "createdAt": lambda complaint: complaint.created_at,
            "updatedAt": lambda complaint: complaint.updated_at,
            "priority": lambda complaint: self.PRIORITY_ORDER[
                complaint.priority
            ],
            "status": lambda complaint: self.STATUS_ORDER[
                complaint.status
            ],
            "title": lambda complaint: complaint.title.casefold()
        }

        complaints = sorted(
            complaints,
            key=lambda complaint: complaint.id
        )

        return sorted(
            complaints,
            key=sort_fields[criteria.sort_by],
            reverse=criteria.sort_direction == "DESC"
        )

    def search_complaints(
        self,
        actor,
        query_params,
        customer_id=None,
        agent_id=None
    ):
        search_values = ComplaintSearchValidator.validate_criteria(
            query_params
        )

        pagination_values = PaginationValidator.validate_pagination(
            query_params
        )

        criteria = ComplaintSearchCriteria(
            **search_values,
            **pagination_values
        )

        if customer_id is not None:
            complaints = self._get_customer_complaints(
                actor,
                customer_id
            )
        elif agent_id is not None:
            complaints = self._get_agent_complaints(
                actor,
                agent_id
            )
        else:
            complaints = self._get_visible_complaints(actor)

        complaints = self._apply_filters(complaints, criteria)
        complaints = self._sort_complaints(complaints, criteria)

        total_elements = len(complaints)
        total_pages = ceil(total_elements / criteria.size)

        start = criteria.page * criteria.size
        end = start + criteria.size
        page_content = complaints[start:end]

        return {
            "content": page_content,
            "page": criteria.page,
            "size": criteria.size,
            "totalElements": total_elements,
            "totalPages": total_pages
        }
