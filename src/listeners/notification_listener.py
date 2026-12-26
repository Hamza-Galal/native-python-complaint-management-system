from models.Enums.notification_type import NotificationType
from models.Enums.user_role import UserRole


class NotificationListener:
    """Creates notifications for important complaint events.

    Internal notes never notify anyone, and no message contains comment
    content."""

    def __init__(
        self,
        notification_service,
        complaint_repository,
        customer_repository,
        agent_repository,
        user_repository
    ):
        self.notification_service = notification_service
        self.complaint_repository = complaint_repository
        self.customer_repository = customer_repository
        self.agent_repository = agent_repository
        self.user_repository = user_repository


    def _customer_user_id(self, complaint):
        customer = self.customer_repository.find_by_id(complaint.customer_id)
        return customer.user_id if customer else None

    def _agent_user_id(self, complaint):
        if complaint.assigned_agent_id is None:
            return None
        agent = self.agent_repository.find_by_id(complaint.assigned_agent_id)
        if agent is None or not agent.is_active:
            return None
        return agent.user_id
    
    def _admin_user_ids(self):
        return [
            user.id for user in self.user_repository.find_all()
            if user.role == UserRole.ADMIN and user.is_active
        ]

    def _notify(self, recipients, type, message, complaint_id):
        seen = set()
        for user_id in recipients:
            if user_id is None or user_id in seen:
                continue
            seen.add(user_id)
            self.notification_service.create(
                user_id, type, message, complaint_id
            )

    def _complaint(self, complaint_id):
        return self.complaint_repository.find_by_id(complaint_id)

    # ---- handlers

    def on_assigned(self, event):
        complaint = self._complaint(event.complaint_id)
        agent = self.agent_repository.find_by_id(event.new_agent_id)
        if complaint is None or agent is None:
            return
        self._notify(
            [agent.user_id], NotificationType.COMPLAINT_ASSIGNED,
            f"Complaint {complaint.id} has been assigned to you.",
            complaint.id
        )

    def on_status_changed(self, event):
        complaint = self._complaint(event.complaint_id)
        if complaint is None:
            return
        customer_user_id = self._customer_user_id(complaint)
        if customer_user_id == event.actor_user_id:
            return
        self._notify(
            [customer_user_id],
            NotificationType.STATUS_CHANGED,
            f"Your complaint status changed from {event.previous_status} "
            f"to {event.new_status}.",
            complaint.id
        )

    def on_resolved(self, event):
        complaint = self._complaint(event.complaint_id)
        if complaint is None:
            return
        self._notify(
            [self._customer_user_id(complaint)],
            NotificationType.COMPLAINT_RESOLVED,
            "Your complaint has been resolved.",
            complaint.id
        )

    def on_reopened(self, event):
        complaint = self._complaint(event.complaint_id)
        if complaint is None:
            return
        agent_user_id = self._agent_user_id(complaint)
        recipients = (
            [agent_user_id] if agent_user_id is not None
            else self._admin_user_ids()
        )
        self._notify(
            recipients, NotificationType.COMPLAINT_REOPENED,
            f"Complaint {complaint.id} has been reopened.",
            complaint.id
        )
        customer_user_id = self._customer_user_id(complaint)
        if customer_user_id != event.actor_user_id:
            self._notify(
                [customer_user_id], NotificationType.COMPLAINT_REOPENED,
                "Your complaint has been reopened.",
                complaint.id
            )        

    def on_new_comment(self, event):
        if event.is_internal:
            return  # internal notes never notify anyone

        complaint = self._complaint(event.complaint_id)
        author = self.user_repository.find_by_id(event.author_user_id)
        if complaint is None or author is None:
            return

        if author.role in (UserRole.AGENT, UserRole.ADMIN):
            recipients = [self._customer_user_id(complaint)]
            message = "Support added a response to your complaint."
        else:
            agent_user_id = self._agent_user_id(complaint)
            recipients = (
                [agent_user_id] if agent_user_id is not None
                else self._admin_user_ids()
            )
            message = (
                f"The customer added a comment to complaint {complaint.id}."
            )
        self._notify(
            recipients, NotificationType.NEW_PUBLIC_COMMENT,
            message, complaint.id
        )

    def on_escalated(self, event):
        complaint = self._complaint(event.complaint_id)
        if complaint is None:
            return
        self._notify(
            [self._agent_user_id(complaint)] + self._admin_user_ids(),
            NotificationType.COMPLAINT_ESCALATED,
            f"Complaint {complaint.id} breached its response deadline.",
            complaint.id
        )
