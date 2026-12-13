from dataclasses import dataclass
from typing import Optional


@dataclass
class FeedbackResponse:
    id: str
    complaint_id: str
    customer_id: str
    rating: int
    comment: Optional[str]
    created_at: str

    def to_dict(self):
        return {
            "id": self.id,
            "complaintId": self.complaint_id,
            "customerId": self.customer_id,
            "rating": self.rating,
            "comment": self.comment,
            "createdAt": self.created_at,
        }