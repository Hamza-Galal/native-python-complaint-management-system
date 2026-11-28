
from dtos.Request.create_complaint_request import CreateComplaintRequest
from dtos.Response.complaint_response import ComplaintResponse


class ComplaintMapper:

    @staticmethod
    def from_create_dict(data):
        return CreateComplaintRequest(
            title=data.get("title"),
            description=data.get("description"),
            category_id=data.get("categoryId")
        )

    @staticmethod
    def to_response(complaint) -> ComplaintResponse:
        return ComplaintResponse(
            id=complaint.id,
            title=complaint.title,
            description=complaint.description,
            status=complaint.status.value,
            priority=complaint.priority.value,
            category_id=complaint.category_id,
            customer_id=complaint.customer_id,
            assigned_agent_id=complaint.assigned_agent_id,
            created_at=complaint.created_at.isoformat(),
            updated_at=complaint.updated_at.isoformat(),
            first_response_at=(
                complaint.first_response_at.isoformat()
                if complaint.first_response_at else None
            ),
            resolved_at=(
                complaint.resolved_at.isoformat()
                if complaint.resolved_at else None
            ),
            reopened_at=(
                complaint.reopened_at.isoformat()
                if complaint.reopened_at else None
            ),
            closed_at=(
                complaint.closed_at.isoformat()
                if complaint.closed_at else None
            ),
        )
