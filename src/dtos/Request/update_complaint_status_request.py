from dataclasses import dataclass
from typing import Any


@dataclass
class UpdateComplaintStatusRequest:
    status: Any
    reason: Any = None