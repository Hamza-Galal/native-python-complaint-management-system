from dataclasses import dataclass
from typing import Optional


@dataclass
class RegisterResponse:
    id: str
    name: str
    email: str
    role: str
    customer_id: Optional[str]
    agent_id: Optional[str]

    def to_dict(self):
        return{
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "customerId": self.customer_id,
            "agentId": self.agent_id,
        }
