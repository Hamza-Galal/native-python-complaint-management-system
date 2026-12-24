from dataclasses import dataclass
from typing import Optional


@dataclass
class ReportResponse:
    """Status statistics, used by the summary and date-range reports."""
    total_complaints: int
    status_counts: dict
    date_from: Optional[str] = None
    date_to: Optional[str] = None

    def to_dict(self):
        result = {}
        if self.date_from is not None:
            result["from"] = self.date_from
            result["to"] = self.date_to

        result["totalComplaints"] = self.total_complaints
        result.update(self.status_counts)
        return result


@dataclass
class PriorityReportResponse:
    priority: str
    count: int

    def to_dict(self):
        return {"priority": self.priority, "count": self.count}


@dataclass
class CategoryReportResponse:
    category_id: str
    category_name: str
    count: int

    def to_dict(self):
        return {
            "categoryId": self.category_id,
            "categoryName": self.category_name,
            "count": self.count,
        }


@dataclass
class AgentPerformanceResponse:
    agent_id: str
    name: str
    active: bool
    assigned_total: int
    active_complaints: int
    resolved_count: int
    average_resolution_hours: Optional[float]
    average_rating: Optional[float]

    def to_dict(self):
        return {
            "agentId": self.agent_id,
            "name": self.name,
            "active": self.active,
            "assignedTotal": self.assigned_total,
            "activeComplaints": self.active_complaints,
            "resolvedCount": self.resolved_count,
            "averageResolutionHours": self.average_resolution_hours,
            "averageRating": self.average_rating,
        }