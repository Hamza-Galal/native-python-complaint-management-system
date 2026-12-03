from dataclasses import dataclass


@dataclass
class AgentResponse:
    id: str
    user_id: str
    name: str
    email: str
    active: bool
    created_at: str
    updated_at: str

    def to_dict(self):
        return {
            "id": self.id,
            "userId": self.user_id,
            "name": self.name,
            "email": self.email,
            "active": self.active,
            "createdAt": self.created_at,
            "updatedAt": self.updated_at,
        }
