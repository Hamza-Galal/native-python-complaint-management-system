import threading
from datetime import datetime, timezone

from models.agent import Agent
from repositories.agent_repository import AgentRepository


class InMemoryAgentRepository(AgentRepository):

    def __init__(self):
        self.agents = {}
        self._lock = threading.RLock()

    def save(self, agent: Agent) -> Agent:
        with self._lock:
            self.agents[agent.id] = agent
            return agent

    def find_by_id(self, agent_id: str) -> Agent | None:
        with self._lock:
            return self.agents.get(agent_id)

    def find_by_user_id(self, user_id: str) -> Agent | None:
        with self._lock:
            for agent in self.agents.values():
                if agent.user_id == user_id:
                    return agent
            return None

    def find_all(self) -> list[Agent]:
        with self._lock:
            return list(self.agents.values())

    def update(self, agent: Agent) -> Agent | None:
        with self._lock:
            if agent.id not in self.agents:
                return None
            self.agents[agent.id] = agent
            return agent

    def deactivate(self, agent_id: str) -> Agent | None:
        with self._lock:
            agent = self.find_by_id(agent_id)
            if agent is None:
                return None
            agent.is_active = False
            agent.updated_at = datetime.now(timezone.utc)
            return self.update(agent)

    def delete(self, agent_id: str) -> None:
        with self._lock:
            self.agents.pop(agent_id, None)