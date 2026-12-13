import threading

from models.resolution import Resolution
from repositories.resolution_repository import ResolutionRepository


class InMemoryResolutionRepository(ResolutionRepository):

    def __init__(self):
        self.resolutions = {}
        self._lock = threading.RLock()

    def save(self, resolution: Resolution) -> Resolution:
        with self._lock:
            self.resolutions[resolution.id] = resolution
            return resolution

    def find_by_id(self, resolution_id: str) -> Resolution | None:
        with self._lock:
            return self.resolutions.get(resolution_id)

    def find_by_complaint_id(self, complaint_id: str) -> list[Resolution]:
        with self._lock:
            found = [r for r in self.resolutions.values()
                     if r.complaint_id == complaint_id]
        return sorted(found, key=lambda r: r.resolved_at)