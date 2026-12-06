import threading
from datetime import datetime, timezone

from models.complaint_category import ComplaintCategory
from repositories.category_repository import CategoryRepository


class InMemoryCategoryRepository(CategoryRepository):

    def __init__(self):
        self.categories = {}
        self._lock = threading.RLock()

    def save(self, category: ComplaintCategory) -> ComplaintCategory:
        with self._lock:
            self.categories[category.id] = category
            return category

    def find_by_id(self, category_id: str) -> ComplaintCategory | None:
        with self._lock:
            return self.categories.get(category_id)

    def find_by_name(self, name: str) -> ComplaintCategory | None:
        wanted = name.strip().casefold()
        with self._lock:
            for category in self.categories.values():
                if category.name.strip().casefold() == wanted:
                    return category
            return None

    def find_all(self) -> list[ComplaintCategory]:
        with self._lock:
            return list(self.categories.values())

    def update(self, category: ComplaintCategory) -> ComplaintCategory | None:
        with self._lock:
            if category.id not in self.categories:
                return None
            self.categories[category.id] = category
            return category

    def deactivate(self, category_id: str) -> ComplaintCategory | None:
        with self._lock:
            category = self.find_by_id(category_id)
            if category is None:
                return None
            category.is_active = False
            category.updated_at = datetime.now(timezone.utc)
            return self.update(category)