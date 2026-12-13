from abc import ABC, abstractmethod

from models.resolution import Resolution


class ResolutionRepository(ABC):

    @abstractmethod
    def save(self, resolution: Resolution) -> Resolution:
        pass

    @abstractmethod
    def find_by_id(self, resolution_id: str) -> Resolution | None:
        pass

    @abstractmethod
    def find_by_complaint_id(self, complaint_id: str) -> list[Resolution]:
        """All resolutions of a complaint, oldest first (latest is current)."""
        pass