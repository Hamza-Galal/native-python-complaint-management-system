from dataclasses import dataclass
from typing import Any


@dataclass
class SubmitFeedbackRequest:
    rating: Any
    comment: Any = None