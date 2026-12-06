import threading
import uuid
from datetime import datetime, timezone

from models.Enums.user_role import UserRole
from models.complaint import Complaint

from exceptions.forbidden_exception import ForbiddenException

from validators.complaint_validator import ComplaintValidator

from events.complaint_submitted_event import ComplaintSubmittedEvent


class ComplaintService:

    def __init__(
        self,
        complaint_repository,
        customer_repository,
        category_service,
        event_publisher,
        lock = None
    ):
        self.complaint_repository = complaint_repository
        self.customer_repository = customer_repository
        self.category_service = category_service
        self.event_publisher = event_publisher
        self._lock = lock if lock is not None else threading.RLock()

    def _get_active_customer(self, actor):

        if actor.role != UserRole.CUSTOMER:
            raise ForbiddenException()

        customer = self.customer_repository.find_by_user_id(
            actor.user_id
        )

        if customer is None or not customer.is_active:
            raise ForbiddenException(
                "Active customer profile is required."
            )

        return customer

    def _validate_complaint(self, request):

        ComplaintValidator.validate_create_request(request)

        self.category_service.get_active_category(
            request.category_id
        )

    def create(self, actor, request) -> Complaint:

        with self._lock:
            # 1. Verify customer
            customer = self._get_active_customer(actor)

            # 2. Validate request and category
            self._validate_complaint(request)

            # 3. Generate ID and timestamp
            now = datetime.now(timezone.utc)

            # 4. Create complaint
            complaint = Complaint(
                id=str(uuid.uuid4()),
                title=request.title.strip(),
                description=request.description.strip(),
                category_id=request.category_id,
                customer_id=customer.id,
                created_at=now,
                updated_at=now
            )

            # 5. Save complaint
            saved_complaint = self.complaint_repository.save(
                complaint
            )

            # 6. Publish event
            event = ComplaintSubmittedEvent(
                complaint_id=saved_complaint.id,
                customer_id=customer.id,
                created_at=now
            )

            self.event_publisher.publish(event)

            return saved_complaint