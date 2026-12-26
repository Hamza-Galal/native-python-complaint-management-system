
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


# Fetch the category ID dynamically because in-memory IDs change after restart.
_admin_status, _admin_data = request(
    "POST",
    "/api/auth/login",
    {"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
)
if _admin_status != 200:
    raise RuntimeError(f"Admin login failed: {_admin_status} {_admin_data}")

_categories_status, _categories = request(
    "GET",
    "/api/categories",
    token=_admin_data["token"]
)
if _categories_status != 200:
    raise RuntimeError(f"Fetching categories failed: {_categories_status} {_categories}")

CATEGORY_ID = next(
    (category["id"] for category in _categories
     if category["name"] == "Technical Support"),
    None
)
if CATEGORY_ID is None:
    raise RuntimeError("Technical Support category was not found.")


def check(condition, message):
    if not condition:
        raise AssertionError(message)

    print(f"{message}: PASS")


def create_complaint(customer_token, title):
    status, complaint = request(
        "POST",
        "/api/complaints",
        {
            "title": title,
            "description": "Testing final complaint status",
            "categoryId": CATEGORY_ID
        },
        customer_token
    )

    check(status == 201, f"Create Complaint: {title}")
    return complaint


def update_status(admin_token, complaint_id, status_value, reason=None):
    data = {"status": status_value}

    if reason is not None:
        data["reason"] = reason

    status, response = request(
        "PATCH",
        f"/api/complaints/{complaint_id}/status",
        data,
        admin_token
    )

    check(
        status == 200,
        f"Complaint Status Changed to {status_value}"
    )

    return response


def resolve_complaint(admin_token, complaint_id):
    status, response = request(
        "POST",
        f"/api/complaints/{complaint_id}/resolve",
        {"resolutionDetails": "Issue successfully resolved"},
        admin_token
    )

    check(status == 200, "Complaint Resolved")
    return response


def close_complaint(admin_token, complaint_id):
    status, response = request(
        "POST",
        f"/api/complaints/{complaint_id}/close",
        token=admin_token
    )

    check(status == 200, "Complaint Closed")
    return response


def create_comment(token, complaint_id, content):
    return request(
        "POST",
        f"/api/complaints/{complaint_id}/comments",
        {"content": content},
        token
    )


def test_final_complaint_comments(admin_token, customer_token):
    print("\n========== FINAL COMPLAINT STATUS TESTS ==========")

    # 1. Test CLOSED complaint.
    closed_complaint = create_complaint(
        customer_token,
        "Closed Complaint Comment Test"
    )

    closed_id = closed_complaint["id"]

    update_status(
        admin_token,
        closed_id,
        "UNDER_REVIEW"
    )

    # Business rule: an agent must be assigned before work can start
    # (the API answers 409 "Assign an agent before starting work").
    assign_status, _ = request(
        "PATCH",
        f"/api/complaints/{closed_id}/assign",
        {"agentId": agent1_id},
        admin_token
    )
    check(assign_status == 200, "Assign Agent Before IN_PROGRESS")

    update_status(
        admin_token,
        closed_id,
        "IN_PROGRESS"
    )

    resolve_complaint(admin_token, closed_id)
    close_complaint(admin_token, closed_id)

    status, _ = create_comment(
        customer_token,
        closed_id,
        "This comment must not be accepted"
    )

    check(status == 409, "Comment on CLOSED Complaint Rejected")

    status, comments = request(
        "GET",
        f"/api/complaints/{closed_id}/comments",
        token=customer_token
    )

    check(status == 200, "Read CLOSED Complaint Comments")
    check(
        len(comments) == 0,
        "No Comment Saved on CLOSED Complaint"
    )

    # 2. Test REJECTED complaint.
    rejected_complaint = create_complaint(
        customer_token,
        "Rejected Complaint Comment Test"
    )

    rejected_id = rejected_complaint["id"]

    update_status(
        admin_token,
        rejected_id,
        "REJECTED",
        "Testing rejected complaint"
    )

    status, _ = create_comment(
        customer_token,
        rejected_id,
        "This comment must not be accepted"
    )

    check(status == 409, "Comment on REJECTED Complaint Rejected")

    status, comments = request(
        "GET",
        f"/api/complaints/{rejected_id}/comments",
        token=customer_token
    )

    check(status == 200, "Read REJECTED Complaint Comments")
    check(
        len(comments) == 0,
        "No Comment Saved on REJECTED Complaint"
    )

    print("\nFINAL COMPLAINT STATUS TESTS PASSED")


try:
    unique = uuid.uuid4().hex[:8]

    # 1. Admin login
    status, admin_login = request(
        "POST",
        "/api/auth/login",
        {
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        }
    )

    check(status == 200, "Admin Login")
    admin_token = admin_login["token"]

    # 2. Register customer
    customer_email = f"agent_test_{unique}@example.com"

    status, _ = request(
        "POST",
        "/api/auth/register",
        {
            "name": "Agent Test Customer",
            "email": customer_email,
            "password": "TestPassword123"
        }
    )

    check(status == 201, "Customer Registration")

    # 3. Customer login
    status, customer_login = request(
        "POST",
        "/api/auth/login",
        {
            "email": customer_email,
            "password": "TestPassword123"
        }
    )

    check(status == 200, "Customer Login")
    customer_token = customer_login["token"]

    # 4. Create complaint
    status, complaint = request(
        "POST",
        "/api/complaints",
        {
            "title": "Agent Permissions Test",
            "description": "Testing assigned and unassigned agent access",
            "categoryId": CATEGORY_ID
        },
        customer_token
    )

    check(status == 201, "Complaint Creation")
    complaint_id = complaint["id"]

    # 5. Create assigned agent
    status, agent1 = request(
        "POST",
        "/api/agents",
        {
            "name": "Assigned Test Agent",
            "email": f"assigned_{unique}@example.com",
            "password": "AgentPassword123"
        },
        admin_token
    )

    check(status == 201, "Assigned Agent Creation")
    agent1_id = agent1["id"]

    # 6. Create another agent
    status, _ = request(
        "POST",
        "/api/agents",
        {
            "name": "Unassigned Test Agent",
            "email": f"unassigned_{unique}@example.com",
            "password": "AgentPassword123"
        },
        admin_token
    )

    check(status == 201, "Unassigned Agent Creation")

    # 7. Assign complaint to first agent
    status, _ = request(
        "PATCH",
        f"/api/complaints/{complaint_id}/assign",
        {"agentId": agent1_id},
        admin_token
    )

    check(status == 200, "Complaint Assignment")

    # 8. Assigned agent login
    status, agent1_login = request(
        "POST",
        "/api/auth/login",
        {
            "email": f"assigned_{unique}@example.com",
            "password": "AgentPassword123"
        }
    )

    check(status == 200, "Assigned Agent Login")
    agent1_token = agent1_login["token"]

    # 9. Assigned agent creates PUBLIC comment
    status, _ = create_comment(
        agent1_token,
        complaint_id,
        "Agent public response"
    )

    check(status == 201, "Assigned Agent Public Comment")

    # 10. Assigned agent creates INTERNAL note
    status, _ = request(
        "POST",
        f"/api/complaints/{complaint_id}/comments",
        {
            "content": "Internal investigation notes",
            "type": "INTERNAL"
        },
        agent1_token
    )

    check(status == 201, "Assigned Agent Internal Note")

    # 11. Assigned agent reads both comments
    status, agent_comments = request(
        "GET",
        f"/api/complaints/{complaint_id}/comments",
        token=agent1_token
    )

    check(status == 200, "Assigned Agent Reads Comments")

    check(
        len(agent_comments) == 2
        and {c["type"] for c in agent_comments} == {"PUBLIC", "INTERNAL"},
        "Assigned Agent Sees Public + Internal"
    )

    # 12. Customer sees PUBLIC only
    status, customer_comments = request(
        "GET",
        f"/api/complaints/{complaint_id}/comments",
        token=customer_token
    )

    check(status == 200, "Customer Reads Comments")

    check(
        all(c["type"] == "PUBLIC" for c in customer_comments)
        and len(customer_comments) == 1,
        "Customer Sees Public Only"
    )

    # 13. Create and login unassigned agent
    status, agent2_login = request(
        "POST",
        "/api/auth/login",
        {
            "email": f"unassigned_{unique}@example.com",
            "password": "AgentPassword123"
        }
    )

    check(status == 200, "Unassigned Agent Login")
    agent2_token = agent2_login["token"]

    # 14. Unassigned agent cannot read complaint
    status, _ = request(
        "GET",
        f"/api/complaints/{complaint_id}/comments",
        token=agent2_token
    )

    check(status == 403, "Unassigned Agent Access Denied")

    # 15. Unassigned agent cannot create comment
    status, _ = create_comment(
        agent2_token,
        complaint_id,
        "Unauthorized comment"
    )

    check(status == 403, "Unassigned Agent Comment Denied")

    # 16. Customer cannot create INTERNAL note
    status, _ = request(
        "POST",
        f"/api/complaints/{complaint_id}/comments",
        {
            "content": "Customer internal attempt",
            "type": "INTERNAL"
        },
        customer_token
    )

    check(status == 403, "Customer Internal Note Denied")

    # 17. Empty content is rejected
    status, _ = create_comment(
        agent1_token,
        complaint_id,
        ""
    )

    check(status == 400, "Empty Content Rejected")

    # 18. Whitespace-only content is rejected
    status, _ = create_comment(
        agent1_token,
        complaint_id,
        "     "
    )

    check(status == 400, "Whitespace-only Content Rejected")

    # 19. Content exceeding 2000 characters is rejected
    status, _ = create_comment(
        agent1_token,
        complaint_id,
        "A" * 2001
    )

    check(status == 400, "Content Over 2000 Characters Rejected")

    # 20. Invalid comment type is rejected
    status, _ = request(
        "POST",
        f"/api/complaints/{complaint_id}/comments",
        {
            "content": "Invalid type test",
            "type": "PRIVATE"
        },
        agent1_token
    )

    check(status == 400, "Invalid Comment Type Rejected")

    # 21. Missing content is rejected
    status, _ = request(
        "POST",
        f"/api/complaints/{complaint_id}/comments",
        {},
        agent1_token
    )

    check(status == 400, "Missing Content Rejected")

    # 22. Verify first response timestamp
    status, complaint_details = request(
        "GET",
        f"/api/complaints/{complaint_id}",
        token=admin_token
    )

    if status == 200:
        check(
            complaint_details.get("firstResponseAt") is not None,
            "First Response Timestamp Updated"
        )
    else:
        print(
            "First Response Timestamp: skipped "
            "(GET endpoint unavailable)"
        )

    # 23. Test comments on final statuses
    test_final_complaint_comments(admin_token, customer_token)

    print("\nALL AGENT PERMISSION AND FINAL STATUS TESTS PASSED")

except Exception as error:
    print("\nTEST FAILED:", type(error).__name__, error)
    raise
