from abc import ABC, abstractmethod

from models.agent import Agent


class AgentRepository(ABC):

    @abstractmethod
    def save(self, agent: Agent) -> Agent:
        pass

    @abstractmethod
    def find_by_id(self, agent_id: str) -> Agent | None:
        pass

    @abstractmethod
    def find_by_user_id(self, user_id: str) -> Agent | None:
        pass

    @abstractmethod
    def find_all(self) -> list[Agent]:
        pass

    @abstractmethod
    def update(self, agent: Agent) -> Agent | None:
        pass

    @abstractmethod
    def deactivate(self, agent_id: str) -> Agent | None:
        pass

    @abstractmethod
    def delete(self, agent_id: str) -> None:
        pass
