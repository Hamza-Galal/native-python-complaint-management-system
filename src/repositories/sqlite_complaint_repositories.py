import json
from datetime import datetime
from enum import Enum

from events.audit_event import AuditEvent
from models.audit_log import AuditLog
from models.complaint import Complaint
from models.complaint_comment import ComplaintComment
from models.complaint_history import ComplaintHistory
from models.Enums.comment_type import CommentType
from models.Enums.complaint_priority import ComplaintPriority
from models.Enums.complaint_status import ComplaintStatus
from models.Enums.history_change_type import HistoryChangeType
from models.Enums.notification_type import NotificationType
from models.escalation import Escalation
from models.feedback import Feedback
from models.notification import Notification
from models.resolution import Resolution
from repositories.audit_event_repository import AuditEventRepository
from repositories.audit_log_repository import AuditLogRepository
from repositories.comment_repository import CommentRepository
from repositories.complaint_history_repository import ComplaintHistoryRepository
from repositories.complaint_repository import ComplaintRepository
from repositories.escalation_repository import EscalationRepository
from repositories.feedback_repository import FeedbackRepository
from repositories.notification_repository import NotificationRepository
from repositories.resolution_repository import ResolutionRepository
from repositories.sqlite_repositories import SqliteTable, query, run, when


class RecordTable(SqliteTable):
    model = None
    dates = ()
    enums = {}
    renames = {}  # column name -> model attribute

    def _values(self, item):
        values = []
        for column in self.fields:
            value = getattr(item, self.renames.get(column, column))
            if isinstance(value, datetime):
                value = value.isoformat()
            elif isinstance(value, Enum):
                value = value.value
            values.append(value)
        return values

    def to_model(self, row):
        data = {self.renames.get(k, k): row[k] for k in row.keys()}
        for name in self.dates:
            if data[name] is not None:
                data[name] = when(data[name])
        for name, enum in self.enums.items():
            data[name] = enum(data[name])
        return self.model(**data)

    def _where(self, column, value):
        return self._find(f"WHERE {column} = ? ORDER BY rowid", (value,))

    def find_all(self):
        return self._find("ORDER BY rowid")

    def _keep_only(self, ids):
        """Used by the services to undo rows added by a failed operation."""
        for item in self.find_all():
            if item.id not in ids:
                self.delete(item.id)


class Snapshot:
    """Imitates the dict/list the services reach into on the in-memory classes."""

    def __init__(self, repository):
        self.repository = repository
        self.items = {item.id: item for item in repository.find_all()}

    def keys(self):
        return self.items.keys()

    def __getitem__(self, key):
        return self.items[key]

    def __iter__(self):
        return iter(self.items.values())

    def clear(self):
        pass  # update() / slice assignment does the restore

    def update(self, saved):
        self.repository._keep_only(set(saved))

    def __setitem__(self, _slice, records):
        self.repository._keep_only({record.id for record in records})


class SqliteComplaintRepository(RecordTable, ComplaintRepository):
    table = "complaints"
    model = Complaint
    fields = ("id", "title", "description", "category_id", "customer_id",
              "assigned_agent_id", "status", "priority", "created_at",
              "updated_at", "first_response_at", "resolved_at",
              "reopened_at", "closed_at")
    dates = ("created_at", "updated_at", "first_response_at",
             "resolved_at", "reopened_at", "closed_at")
    enums = {"status": ComplaintStatus, "priority": ComplaintPriority}

    def find_by_customer_id(self, customer_id):
        return self._where("customer_id", customer_id)

    def find_by_status(self, status):
        return self._where("status", status.value)

    def find_by_priority(self, priority):
        return self._where("priority", priority.value)

    def find_by_category_id(self, category_id):
        return self._where("category_id", str(category_id))

    def find_by_assigned_agent_id(self, agent_id):
        return self._where("assigned_agent_id", agent_id)

    def find_by_criteria(self, criteria):
        found = self.find_all()
        if criteria.status is not None:
            found = [c for c in found if c.status == criteria.status]
        if criteria.priority is not None:
            found = [c for c in found if c.priority == criteria.priority]
        if criteria.category_id is not None:
            found = [c for c in found
                     if c.category_id == str(criteria.category_id)]
        if criteria.search:
            text = criteria.search.casefold()
            found = [c for c in found if text in c.title.casefold()
                     or text in c.description.casefold()]
        return found

    def delete(self, complaint_id):
        return run("DELETE FROM complaints WHERE id = ?", (complaint_id,)) > 0


class SqliteHistoryRepository(RecordTable, ComplaintHistoryRepository):
    table = "complaint_history"
    model = ComplaintHistory
    fields = ("id", "complaint_id", "change_type", "previous_value",
              "new_value", "actor_user_id", "reason", "created_at")
    dates = ("created_at",)
    enums = {"change_type": HistoryChangeType}

    @property
    def records(self):
        return Snapshot(self)

    def find_by_complaint_id(self, complaint_id):
        return self._where("complaint_id", complaint_id)


class SqliteCommentRepository(RecordTable, CommentRepository):
    table = "comments"
    model = ComplaintComment
    fields = ("id", "complaint_id", "author_user_id", "content", "type",
              "created_at")
    dates = ("created_at",)
    enums = {"type": CommentType}

    @property
    def comments(self):
        return Snapshot(self)

    def find_by_complaint_id(self, complaint_id):
        return self._where("complaint_id", complaint_id)


class SqliteResolutionRepository(RecordTable, ResolutionRepository):
    table = "resolutions"
    model = Resolution
    fields = ("id", "complaint_id", "resolved_by_user_id",
              "resolution_details", "resolved_at")
    dates = ("resolved_at",)

    @property
    def resolutions(self):
        return Snapshot(self)

    def find_by_complaint_id(self, complaint_id):
        return self._where("complaint_id", complaint_id)


class SqliteFeedbackRepository(RecordTable, FeedbackRepository):
    table = "feedback"
    model = Feedback
    fields = ("id", "complaint_id", "customer_id", "agent_id", "rating",
              "comment", "created_at")
    dates = ("created_at",)

    def find_by_complaint_id(self, complaint_id):
        found = self._where("complaint_id", complaint_id)
        return found[-1] if found else None

    def find_by_agent_id(self, agent_id):
        return self._where("agent_id", agent_id)

    def exists_by_complaint_id(self, complaint_id):
        return self.find_by_complaint_id(complaint_id) is not None


class SqliteEscalationRepository(RecordTable, EscalationRepository):
    table = "escalations"
    model = Escalation
    fields = ("id", "complaint_id", "event_type", "priority_at_escalation",
              "deadline", "created_at")
    dates = ("deadline", "created_at")

    def find_by_complaint_id(self, complaint_id):
        return self._where("complaint_id", complaint_id)

    def find_by_complaint_id_and_event_type(self, complaint_id, event_type):
        return next((e for e in self.find_by_complaint_id(complaint_id)
                     if e.event_type == event_type), None)


class SqliteNotificationRepository(RecordTable, NotificationRepository):
    table = "notifications"
    model = Notification
    fields = ("id", "recipient_user_id", "type", "message", "complaint_id",
              "is_read", "created_at")
    renames = {"is_read": "read"}
    dates = ("created_at",)
    enums = {"type": NotificationType}

    def to_model(self, row):
        item = super().to_model(row)
        item.read = bool(item.read)
        return item

    def find_by_recipient(self, recipient_user_id):
        return self._where("recipient_user_id", recipient_user_id)


class SqliteAuditLogRepository(RecordTable, AuditLogRepository):
    table = "audit_logs"
    model = AuditLog
    fields = ("id", "actor_user_id", "actor_role", "action", "entity_type",
              "entity_id", "timestamp", "details")
    dates = ("timestamp",)

    def find_by_entity_type(self, entity_type):
        return self._where("entity_type", entity_type)

    def find_by_actor(self, actor_user_id):
        return self._where("actor_user_id", actor_user_id)


class SqliteAuditEventRepository(AuditEventRepository):
    def save(self, event):
        run("INSERT INTO audit_events (event_type, user_id, created_at, details) "
            "VALUES (?, ?, ?, ?)",
            (event.event_type, event.user_id, event.created_at.isoformat(),
             json.dumps(event.details, default=str)))
        return event

    def _events(self, where="", params=()):
        rows = query(f"SELECT * FROM audit_events {where} ORDER BY rowid", params)
        return [AuditEvent(r["event_type"], r["user_id"], when(r["created_at"]),
                           json.loads(r["details"])) for r in rows]

    def find_all(self):
        return self._events()

    def find_by_user_id(self, user_id):
        return self._events("WHERE user_id = ?", (user_id,))