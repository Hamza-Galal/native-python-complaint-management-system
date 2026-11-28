
from dataclasses import dataclass
from typing import Optional


@dataclass
class ComplaintResponse:
    id: str
    title: str
    description: str
    status: str
    priority: str
    category_id: str
    customer_id: str
    assigned_agent_id: Optional[str]
    created_at: str
    updated_at: str
    first_response_at: Optional[str]
    resolved_at: Optional[str]
    reopened_at: Optional[str]
    closed_at: Optional[str]

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "categoryId": self.category_id,
            "customerId": self.customer_id,
            "assignedAgentId": self.assigned_agent_id,
            "createdAt": self.created_at,
            "updatedAt": self.updated_at,
            "firstResponseAt": self.first_response_at,
            "resolvedAt": self.resolved_at,
            "reopenedAt": self.reopened_at,
            "closedAt": self.closed_at,
        }
