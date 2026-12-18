import json
import urllib.request
import urllib.error
import uuid

BASE_URL = "http://localhost:8880"
ADMIN_EMAIL = "admin@cms.local"
ADMIN_PASSWORD = "Admin@12345"


def request(method, path, data=None, token=None):
    headers = {"Content-Type": "application/json"}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(
        BASE_URL + path,
        data=body,
        headers=headers,
        method=method
    )

    try:
        with urllib.request.urlopen(req) as response:
            raw = response.read()
            return response.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as error:
        raw = error.read().decode()
        try:
            details = json.loads(raw)
        except json.JSONDecodeError:
            details = raw
        return error.code, details


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    print(f"{message}: PASS")


print("\n========== ASSIGNMENT 11 API TESTS ==========")

unique = uuid.uuid4().hex[:8]

# Admin login
status, admin_data = request(
    "POST",
    "/api/auth/login",
    {"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
)
check(status == 200, "Admin Login")
admin_token = admin_data["token"]

# Find category
status, categories = request(
    "GET", "/api/categories", token=admin_token
)
check(status == 200, "Fetch Categories")

category_id = next(
    (item["id"] for item in categories
     if item["name"] == "Technical Support"),
    None
)
check(category_id is not None, "Technical Support Category Found")

# Register customer
customer_email = f"priority_api_{unique}@example.com"

status, _ = request(
    "POST",
    "/api/auth/register",
    {
        "name": "Priority API Customer",
        "email": customer_email,
        "password": "TestPassword123"
    }
)
check(status == 201, "Customer Registration")

status, customer_data = request(
    "POST",
    "/api/auth/login",
    {
        "email": customer_email,
        "password": "TestPassword123"
    }
)
check(status == 200, "Customer Login")
customer_token = customer_data["token"]

# Create complaint
status, complaint = request(
    "POST",
    "/api/complaints",
    {
        "title": "Assignment 11 Priority API Test",
        "description": "Testing priority and SLA endpoints",
        "categoryId": category_id
    },
    customer_token
)
check(status == 201, "Complaint Creation")

complaint_id = complaint["id"]

check(
    complaint.get("priority") == "MEDIUM",
    "New Complaint Default Priority Is MEDIUM"
)

# Change priority to HIGH
status, updated = request(
    "PATCH",
    f"/api/complaints/{complaint_id}/priority",
    {"priority": "HIGH", "reason": "API integration test"},
    admin_token
)
check(status == 200, "Admin Changes Priority Through API")
check(updated.get("priority") == "HIGH", "API Returns Updated Priority")

# Same priority
status, same_priority = request(
    "PATCH",
    f"/api/complaints/{complaint_id}/priority",
    {"priority": "HIGH"},
    admin_token
)
check(
    status == 200 and same_priority.get("priority") == "HIGH",
    "Same Priority Request Returns 200"
)

# Invalid priority
status, _ = request(
    "PATCH",
    f"/api/complaints/{complaint_id}/priority",
    {"priority": "NOT_A_PRIORITY"},
    admin_token
)
check(status == 400, "Invalid Priority Returns HTTP 400")

# Customer cannot change priority
status, _ = request(
    "PATCH",
    f"/api/complaints/{complaint_id}/priority",
    {"priority": "URGENT"},
    customer_token
)
check(status == 403, "Customer Priority Change Returns HTTP 403")

# Get SLA
status, sla = request(
    "GET",
    f"/api/complaints/{complaint_id}/sla",
    token=admin_token
)
check(status == 200, "Get Complaint SLA")
check(
    sla.get("priority") == "HIGH"
    and sla.get("targetHours") == 24,
    "SLA Reflects HIGH Priority and 24 Hours"
)
check(
    sla.get("responded") is False
    and sla.get("overdue") is False,
    "New Complaint SLA Is Not Overdue"
)

# Customer cannot view overdue list
status, _ = request(
    "GET",
    "/api/complaints/overdue",
    token=customer_token
)
check(status == 403, "Customer Overdue List Access Returns HTTP 403")

# Admin overdue list and pagination shape
status, overdue = request(
    "GET",
    "/api/complaints/overdue?page=0&size=10",
    token=admin_token
)
check(status == 200, "Admin Gets Overdue Complaints")
check(
    isinstance(overdue, dict)
    and all(key in overdue for key in (
        "content", "page", "size", "totalElements", "totalPages"
    )),
    "Overdue API Returns Pagination Structure"
)

# Create another complaint to test final status
status, final_complaint = request(
    "POST",
    "/api/complaints",
    {
        "title": "Assignment 11 Final Status Test",
        "description": "Testing priority update restriction",
        "categoryId": category_id
    },
    customer_token
)
check(status == 201, "Final Status Test Complaint Created")

final_id = final_complaint["id"]

status, _ = request(
    "PATCH",
    f"/api/complaints/{final_id}/status",
    {"status": "REJECTED", "reason": "API final status test"},
    admin_token
)
check(status == 200, "Complaint Changed to REJECTED")

status, _ = request(
    "PATCH",
    f"/api/complaints/{final_id}/priority",
    {"priority": "HIGH"},
    admin_token
)
check(status == 409, "Final Complaint Priority Change Returns HTTP 409")


# Assigned and unassigned agent permissions
agent1_email = f"assigned_agent_{unique}@example.com"
agent2_email = f"unassigned_agent_{unique}@example.com"

status, agent1 = request(
    "POST",
    "/api/agents",
    {"name": "Assigned Agent", "email": agent1_email, "password": "AgentPass123"},
    admin_token
)
check(status == 201, "Assigned Agent Creation")

status, agent2 = request(
    "POST",
    "/api/agents",
    {"name": "Unassigned Agent", "email": agent2_email, "password": "AgentPass123"},
    admin_token
)
check(status == 201, "Unassigned Agent Creation")

status, agent1_login = request(
    "POST", "/api/auth/login",
    {"email": agent1_email, "password": "AgentPass123"}
)
check(status == 200, "Assigned Agent Login")
agent1_token = agent1_login["token"]

status, agent2_login = request(
    "POST", "/api/auth/login",
    {"email": agent2_email, "password": "AgentPass123"}
)
check(status == 200, "Unassigned Agent Login")
agent2_token = agent2_login["token"]

# Create a complaint and assign it to agent1
status, agent_complaint = request(
    "POST",
    "/api/complaints",
    {
        "title": "Agent Priority Permission Test",
        "description": "Testing assigned and unassigned agent permissions",
        "categoryId": category_id
    },
    customer_token
)
check(status == 201, "Agent Permission Complaint Creation")
agent_complaint_id = agent_complaint["id"]

status, _ = request(
    "PATCH",
    f"/api/complaints/{agent_complaint_id}/assign",
    {"agentId": agent1["id"]},
    admin_token
)
check(status == 200, "Complaint Assigned to Agent")

status, agent_updated = request(
    "PATCH",
    f"/api/complaints/{agent_complaint_id}/priority",
    {"priority": "URGENT", "reason": "Assigned agent test"},
    agent1_token
)
check(
    status == 200 and agent_updated.get("priority") == "URGENT",
    "Assigned Agent Can Change Priority"
)

status, _ = request(
    "PATCH",
    f"/api/complaints/{agent_complaint_id}/priority",
    {"priority": "LOW"},
    agent2_token
)
check(status == 403, "Unassigned Agent Cannot Change Priority")

status, _ = request(
    "GET",
    f"/api/complaints/{agent_complaint_id}/sla",
    token=agent1_token
)
check(status == 200, "Assigned Agent Can View SLA")

status, _ = request(
    "GET",
    f"/api/complaints/{agent_complaint_id}/sla",
    token=agent2_token
)
check(status == 403, "Unassigned Agent Cannot View SLA")
print("\nALL ASSIGNMENT 11 API TESTS PASSED")
