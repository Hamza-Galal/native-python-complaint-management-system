from repositories.audit_event_repository import AuditEventRepository


class PublishingAuditEventRepository(AuditEventRepository):
    """Stores AuditEvents as before and also hands each one to the event
    listeners, so existing services need no changes."""

    def __init__(self, inner: AuditEventRepository, event_publisher):
        self.inner = inner
        self.event_publisher = event_publisher

    def save(self, event):
        saved = self.inner.save(event)
        self.event_publisher.notify(event)
        return saved

    def find_all(self):
        return self.inner.find_all()

    def find_by_user_id(self, user_id):
        return self.inner.find_by_user_id(user_id)
