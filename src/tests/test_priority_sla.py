import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app_container import AppContainer
from models.complaint import Complaint
from models.Enums.user_role import UserRole
from models.Enums.complaint_priority import ComplaintPriority
from models.Enums.complaint_status import ComplaintStatus
from exceptions.invalid_priority_exception import InvalidPriorityException
from exceptions.priority_update_not_allowed_exception import PriorityUpdateNotAllowedException
from exceptions.complaint_access_denied_exception import ComplaintAccessDeniedException


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    print(f"{message}: PASS")


app = AppContainer()

admin = SimpleNamespace(
    user_id="test-admin",
    role=UserRole.ADMIN
)

customer = SimpleNamespace(
    user_id="test-customer",
    role=UserRole.CUSTOMER
)

agent = SimpleNamespace(
    user_id="test-agent",
    role=UserRole.AGENT
)


def create_complaint(complaint_id, created_at=None):
    now = datetime.now(timezone.utc)

    complaint = Complaint(
        id=complaint_id,
        title="Assignment 11 Test",
        description="Testing priority and SLA",
        category_id="test-category",
        customer_id="test-customer",
        created_at=created_at or now,
        updated_at=now
    )

    app.complaint_repository.save(complaint)
    return complaint


print("\n========== PRIORITY TESTS ==========")

complaint = create_complaint("priority-test-1")

app.priority_service.change_priority(
    admin, complaint.id, "HIGH", "Testing priority change"
)

check(
    complaint.priority == ComplaintPriority.HIGH,
    "Admin Changes Priority"
)

check(
    len(app.history_repository.records) == 1,
    "Priority Change Creates History"
)

check(
    len(app.event_publisher.events) == 1,
    "Priority Change Publishes Event"
)

app.priority_service.change_priority(
    admin, complaint.id, "HIGH"
)

check(
    len(app.history_repository.records) == 1
    and len(app.event_publisher.events) == 1,
    "Same Priority Creates No Duplicate History or Event"
)

try:
    app.priority_service.change_priority(admin, complaint.id, "INVALID")
    raise AssertionError("Invalid priority was accepted")
except InvalidPriorityException:
    print("Invalid Priority Rejected: PASS")

try:
    app.priority_service.change_priority(customer, complaint.id, "URGENT")
    raise AssertionError("Customer changed priority")
except ComplaintAccessDeniedException:
    print("Customer Cannot Change Priority: PASS")

final_complaint = create_complaint("priority-final-test")
final_complaint.status = ComplaintStatus.RESOLVED

try:
    app.priority_service.change_priority(admin, final_complaint.id, "HIGH")
    raise AssertionError("Priority changed on final complaint")
except PriorityUpdateNotAllowedException:
    print("Final Complaint Priority Change Rejected: PASS")


print("\n========== SLA CALCULATION TESTS ==========")

expected_hours = {
    ComplaintPriority.LOW: 72,
    ComplaintPriority.MEDIUM: 48,
    ComplaintPriority.HIGH: 24,
    ComplaintPriority.URGENT: 4,
}

for priority, expected in expected_hours.items():
    actual = app.sla_service.__class__.__module__
    from utils.sla_calculator import SlaCalculator
    check(
        SlaCalculator.get_target_hours(priority) == expected,
        f"{priority.value} SLA Target = {expected} Hours"
    )

sla_complaint = create_complaint("sla-test-1")

sla_result = app.sla_service.get_sla(admin, sla_complaint.id)

check(
    sla_result["priority"] == "MEDIUM"
    and sla_result["targetHours"] == 48,
    "New Complaint Has MEDIUM SLA"
)

check(
    sla_result["responded"] is False
    and sla_result["overdue"] is False,
    "New Complaint Is Not Overdue"
)


print("\n========== ESCALATION TESTS ==========")

old_time = datetime.now(timezone.utc) - timedelta(hours=50)

overdue_complaint = create_complaint(
    "overdue-test-1",
    created_at=old_time
)

overdue_result = app.sla_service.get_sla(
    admin, overdue_complaint.id
)

check(
    overdue_result["overdue"] is True,
    "Old Unresponded Complaint Is Overdue"
)

check(
    len(app.escalation_repository.find_by_complaint_id(
        overdue_complaint.id
    )) == 1,
    "First SLA Breach Creates One Escalation"
)

app.sla_service.get_sla(admin, overdue_complaint.id)

check(
    len(app.escalation_repository.find_by_complaint_id(
        overdue_complaint.id
    )) == 1,
    "Repeated SLA Check Does Not Duplicate Escalation"
)

overdue_complaint.first_response_at = datetime.now(timezone.utc)

responded_result = app.sla_service.get_sla(
    admin, overdue_complaint.id
)

check(
    responded_result["responded"] is True
    and responded_result["overdue"] is False
    and responded_result["hoursRemaining"] is None,
    "First Response Prevents Overdue Status"
)


print("\n========== FINAL STATUS AND ADMIN TESTS ==========")

rejected_complaint = create_complaint(
    "rejected-overdue-test",
    created_at=old_time
)

rejected_complaint.status = ComplaintStatus.REJECTED

overdue_list = app.sla_service.get_overdue(admin)

check(
    rejected_complaint.id not in [
        item["complaintId"] for item in overdue_list["content"]
    ],
    "Rejected Complaint Excluded From Overdue List"
)

try:
    app.sla_service.get_overdue(agent)
    raise AssertionError("Non-admin accessed overdue list")
except ComplaintAccessDeniedException:
    print("Non-admin Cannot Access Overdue List: PASS")


print("\nALL ASSIGNMENT 11 SERVICE TESTS PASSED")
