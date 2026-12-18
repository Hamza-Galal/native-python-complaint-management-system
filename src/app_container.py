
import os
import uuid
import threading

from repositories.InMemoryRepository.in_memory_user_repository import InMemoryUserRepository
from repositories.InMemoryRepository.in_memory_token_repository import InMemoryTokenRepository
from repositories.InMemoryRepository.in_memory_category_repository import InMemoryCategoryRepository
from repositories.InMemoryRepository.in_memory_audit_event_repository import InMemoryAuditEventRepository
from repositories.InMemoryRepository.in_memory_customer_repository import InMemoryCustomerRepository
from repositories.InMemoryRepository.in_memory_complaint_repository import InMemoryComplaintRepository
from repositories.InMemoryRepository.in_memory_agent_repository import InMemoryAgentRepository
from repositories.InMemoryRepository.in_memory_complaint_history_repository import InMemoryComplaintHistoryRepository
from repositories.InMemoryRepository.in_memory_escalation_repository import InMemoryEscalationRepository
from repositories.InMemoryRepository.in_memory_resolution_repository import InMemoryResolutionRepository
from repositories.InMemoryRepository.in_memory_feedback_repository import InMemoryFeedbackRepository
from repositories.InMemoryRepository.in_memory_comment_repository import InMemoryCommentRepository

from services.authentication_service import AuthenticationService
from services.authorization_service import AuthorizationService
from services.customer_service import CustomerService
from services.category_service import CategoryService
from services.complaint_service import ComplaintService
from services.complaint_query_service import ComplaintQueryService
from services.agent_service import AgentService
from services.assignment_service import AssignmentService
from services.complaint_workflow_service import ComplaintWorkflowService
from services.resolution_service import ResolutionService
from services.feedback_service import FeedbackService
from services.comment_service import CommentService
from services.priority_service import PriorityService
from services.sla_service import SlaService
from services.escalation_service import EscalationService

from events.event_publisher import EventPublisher

from models.complaint_category import ComplaintCategory
from models.user import User
from models.Enums.user_role import UserRole


class AppContainer:

    ADMIN_EMAIL = "admin@cms.local"
    ADMIN_NAME = "System Administrator"
    DEFAULT_ADMIN_PASSWORD = "Admin@12345"

    DEFAULT_CATEGORIES = [
        "Technical Support",
        "Billing",
        "Delivery",
        "Account Issues",
        "Product Quality",
        "Other",
    ]

    def __init__(self):

        self.user_repository = InMemoryUserRepository()
        self.token_repository = InMemoryTokenRepository()
        self.audit_event_repository = InMemoryAuditEventRepository()
        self.state_lock = threading.RLock()
        self.customer_repository = InMemoryCustomerRepository()

        self.customer_service = CustomerService(
            self.customer_repository,
            self.user_repository,
            self.token_repository,
            self.audit_event_repository,
            self.state_lock
        )

        self.customer_profile_creator = (
            self.customer_service.create_profile_for_user
        )

        self.authentication_service = AuthenticationService(
            self.user_repository,
            self.token_repository,
            self.customer_profile_creator,
            self.audit_event_repository
        )

        self.authorization_service = AuthorizationService()

        self.category_repository = InMemoryCategoryRepository()

        self.category_service = CategoryService(
            self.category_repository,
            self.audit_event_repository,
            self.state_lock
        )

        self.seed_admin_user()
        self.seed_categories()

        self.complaint_repository = InMemoryComplaintRepository()
        self.comment_repository = InMemoryCommentRepository(self.state_lock)

        self.agent_repository = InMemoryAgentRepository()
        self.history_repository = InMemoryComplaintHistoryRepository()
        self.escalation_repository = InMemoryEscalationRepository(self.state_lock)
        self.resolution_repository = InMemoryResolutionRepository()
        self.feedback_repository = InMemoryFeedbackRepository()

        self.event_publisher = EventPublisher()

        self.priority_service = PriorityService(
            self.complaint_repository,
            self.history_repository,
            self.authorization_service,
            self.event_publisher,
            self.state_lock
        )

        self.escalation_service = EscalationService(
            self.escalation_repository,
            self.event_publisher,
            self.state_lock
        )

        self.sla_service = SlaService(
            self.complaint_repository,
            self.authorization_service,
            self.escalation_service,
            self.state_lock
        )

        self.complaint_service = ComplaintService(
            self.complaint_repository,
            self.customer_repository,
            self.category_service,
            self.event_publisher,
            self.state_lock
        )

        self.comment_service = CommentService(
            self.comment_repository,
            self.complaint_repository,
            self.event_publisher,
            self.state_lock
        )

        self.complaint_query_service = ComplaintQueryService(
            self.complaint_repository,
            self.customer_repository,
            self.agent_repository,
            self.authorization_service
        )

        self.agent_service = AgentService(
            self.agent_repository,
            self.user_repository,
            self.token_repository,
            self.complaint_repository,
            self.authentication_service,
            self.audit_event_repository,
            self.state_lock
        )

        self.assignment_service = AssignmentService(
            self.complaint_repository,
            self.agent_repository,
            self.user_repository,
            self.history_repository,
            self.event_publisher,
            self.state_lock
        )

        self.complaint_workflow_service = ComplaintWorkflowService(
            self.complaint_repository,
            self.history_repository,
            self.authorization_service,
            self.event_publisher,
            self.state_lock
        )

        self.resolution_service = ResolutionService(
            self.complaint_repository,
            self.resolution_repository,
            self.history_repository,
            self.authorization_service,
            self.event_publisher,
            self.state_lock
        )

        self.feedback_service = FeedbackService(
            self.complaint_repository,
            self.feedback_repository,
            self.audit_event_repository,
            self.state_lock
        )

    def seed_categories(self):
        for name in self.DEFAULT_CATEGORIES:
            if self.category_repository.find_by_name(name) is None:
                self.category_repository.save(
                    ComplaintCategory(
                        id=str(uuid.uuid4()),
                        name=name
                    )
                )

    def seed_admin_user(self):

        existing_admin = self.user_repository.find_by_email(
            self.ADMIN_EMAIL
        )

        if existing_admin is not None:
            if existing_admin.role != UserRole.ADMIN:
                raise ValueError(
                    "The admin email is already used by a non-admin user."
                )
            return existing_admin

        admin_password = os.getenv(
            "CMS_ADMIN_PASSWORD",
            self.DEFAULT_ADMIN_PASSWORD
        )

        if len(admin_password) < 8:
            raise ValueError(
                "CMS_ADMIN_PASSWORD must be at least 8 characters."
            )

        password_hash, salt = self.authentication_service.hash_password(
            admin_password
        )

        admin_user = User(
            id=str(uuid.uuid4()),
            name=self.ADMIN_NAME,
            email=self.ADMIN_EMAIL,
            password_hash=password_hash,
            salt=salt,
            role=UserRole.ADMIN
        )

        return self.user_repository.save(admin_user)
