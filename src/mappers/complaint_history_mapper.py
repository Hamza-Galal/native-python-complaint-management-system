from dtos.Request.update_complaint_status_request import (
    UpdateComplaintStatusRequest
)
from dtos.Response.complaint_history_response import ComplaintHistoryResponse


class ComplaintHistoryMapper:

    @staticmethod
    def from_status_dict(data: dict) -> UpdateComplaintStatusRequest:
        return UpdateComplaintStatusRequest(
            status=data.get("status"),
            reason=data.get("reason"),
        )

    @staticmethod
    def to_response(record) -> ComplaintHistoryResponse:
        return ComplaintHistoryResponse(
            id=record.id,
            complaint_id=record.complaint_id,
            change_type=record.change_type.value,
            previous_value=record.previous_value,
            new_value=record.new_value,
            actor_user_id=record.actor_user_id,
            reason=record.reason,
            created_at=record.created_at.isoformat(),
        )