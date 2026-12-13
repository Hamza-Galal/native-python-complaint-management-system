from dtos.Request.resolution_request import ResolutionRequest
from dtos.Request.reopen_complaint_request import ReopenComplaintRequest


class ResolutionMapper:

    @staticmethod
    def from_resolve_dict(data: dict) -> ResolutionRequest:
        return ResolutionRequest(
            resolution_details=data.get("resolutionDetails")
        )

    @staticmethod
    def from_reopen_dict(data: dict) -> ReopenComplaintRequest:
        return ReopenComplaintRequest(reason=data.get("reason"))