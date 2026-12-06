import threading

from models.user import User
from repositories.user_repository import UserRepository


class InMemoryUserRepository(UserRepository):

    def __init__(self):
        self.users = {}
        self._lock = threading.RLock()

    def save(self, user: User) -> User:
        with self._lock:
            self.users[user.id] = user
            return user

    def find_by_email(self, email: str) -> User | None:
        normalized_email = email.strip().lower()
        with self._lock:
            for user in self.users.values():
                if user.email.strip().lower() == normalized_email:
                    return user
            return None

    def find_by_id(self, user_id: str) -> User | None:
        with self._lock:
            return self.users.get(user_id)

    def find_all(self) -> list[User]:
        with self._lock:
            return list(self.users.values())

    def update(self, user: User) -> User | None:
        with self._lock:
            if user.id not in self.users:
                return None
            self.users[user.id] = user
            return user

    def deactivate(self, user_id: str) -> User | None:
        with self._lock:
            user = self.find_by_id(user_id)
            if user is None:
                return None
            user.is_active = False
            return self.update(user)

    def delete(self, user_id: str) -> None:
        with self._lock:
            self.users.pop(user_id, None)