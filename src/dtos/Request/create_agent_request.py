from dataclasses import dataclass
from typing import Any


@dataclass
class CreateAgentRequest:
    name: Any
    email: Any
    password: Any
