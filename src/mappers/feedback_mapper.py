from dtos.Request.submit_feedback_request import SubmitFeedbackRequest
from dtos.Response.feedback_response import FeedbackResponse


class FeedbackMapper:

    @staticmethod
    def from_submit_dict(data: dict) -> SubmitFeedbackRequest:
        return SubmitFeedbackRequest(
            rating=data.get("rating"),
            comment=data.get("comment"),
        )

    @staticmethod
    def to_response(feedback) -> FeedbackResponse:
        return FeedbackResponse(
            id=feedback.id,
            complaint_id=feedback.complaint_id,
            customer_id=feedback.customer_id,
            rating=feedback.rating,
            comment=feedback.comment,
            created_at=feedback.created_at.isoformat(),
        )