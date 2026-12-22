from abc import ABC, abstractmethod

from models.notification import Notification


class NotificationRepository(ABC):

    @abstractmethod
    def save(self, notification: Notification) -> Notification:
        pass

    @abstractmethod
    def find_by_id(self, notification_id: str) -> Notification | None:
        pass

    @abstractmethod
    def find_by_recipient(self, recipient_user_id: str) -> list[Notification]:
        pass

    @abstractmethod
    def update(self, notification: Notification) -> Notification | None:
        pass
