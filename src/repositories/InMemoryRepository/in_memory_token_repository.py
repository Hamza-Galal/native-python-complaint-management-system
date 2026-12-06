import threading

from models.auth_token import AuthToken
from repositories.token_repository import TokenRepository


class InMemoryTokenRepository(TokenRepository):

    def __init__(self):
        self.tokens = {}
        self._lock = threading.RLock()

    def save(self, auth_token: AuthToken) -> AuthToken:
        with self._lock:
            self.tokens[auth_token.token] = auth_token
            return auth_token

    def find_by_token(self, token: str) -> AuthToken | None:
        with self._lock:
            return self.tokens.get(token)

    def delete(self, token: str) -> None:
        with self._lock:
            self.tokens.pop(token, None)

    def delete_all_by_user_id(self, user_id: str) -> None:
        with self._lock:
            to_delete = [
                token for token, auth_token in self.tokens.items()
                if auth_token.user_id == user_id
            ]
            for token in to_delete:
                del self.tokens[token]

    def delete_expired(self, now) -> None:
        with self._lock:
            expired = [
                token for token, auth_token in self.tokens.items()
                if auth_token.expires_at <= now
            ]
            for token in expired:
                del self.tokens[token]

    def exists(self, token: str) -> bool:
        with self._lock:
            return token in self.tokens