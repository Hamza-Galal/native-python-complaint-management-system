import threading

from models.notification import Notification
from repositories.notification_repository import NotificationRepository


class InMemoryNotificationRepository(NotificationRepository):

    def __init__(self):
        self.notifications = {}
        self._lock = threading.RLock()

    def save(self, notification: Notification) -> Notification:
        with self._lock:
            self.notifications[notification.id] = notification
            return notification

    def find_by_id(self, notification_id: str) -> Notification | None:
        with self._lock:
            return self.notifications.get(notification_id)

    def find_by_recipient(self, recipient_user_id: str) -> list[Notification]:
        with self._lock:
            return [
                n for n in self.notifications.values()
                if n.recipient_user_id == recipient_user_id
            ]

    def update(self, notification: Notification) -> Notification | None:
        with self._lock:
            if notification.id not in self.notifications:
                return None
            self.notifications[notification.id] = notification
            return notification
