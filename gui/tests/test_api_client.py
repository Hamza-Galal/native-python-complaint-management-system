"""Integration tests for the GUI API client against a running backend.

Start the backend first:  python src/main.py
Then run:                 python -m pytest gui/tests -q
"""

import uuid

import pytest

from api_client import ApiClient, ApiError
from config import BASE_URL

ADMIN_EMAIL = "admin@cms.local"
ADMIN_PASSWORD = "Admin@12345"


@pytest.fixture(scope="module")
def client():
    """ApiClient that skips the module when the backend is not running."""
    test_client = ApiClient()
    try:
        test_client.get("/api/health")
    except ApiError:
        pytest.skip("backend is not running on %s" % BASE_URL)
    return test_client


@pytest.fixture(scope="module")
def admin(client):
    data = client.post(
        "/api/auth/login",
        {"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
    )
    client.set_token(data["token"])
    return data


def login_client(email, password):
    """Return an ApiClient already authenticated as the given user."""
    test_client = ApiClient()
    data = test_client.post(
        "/api/auth/login", {"email": email, "password": password}
    )
    test_client.set_token(data["token"])
    return test_client


def test_health_is_public(client):
    data = client.get("/api/health")
    assert data["status"] == "UP"


def test_register_creates_customer_role_only(client):
    """Public registration always yields CUSTOMER - even when a role
    is (wrongly) included in the payload, the backend ignores it."""
    email = f"gui_role_{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/auth/register",
        {
            "name": "Role Check",
            "email": email,
            "password": "Password123",
            "role": "ADMIN",   # must be ignored by the backend
        },
    )
    assert response["role"] == "CUSTOMER"


def test_login_returns_token_and_role(client, admin):
    assert admin["token"]
    assert admin["tokenType"] == "Bearer"
    assert admin["user"]["role"] == "ADMIN"


def test_wrong_password_raises_401(client):
    with pytest.raises(ApiError) as excinfo:
        client.post(
            "/api/auth/login",
            {"email": ADMIN_EMAIL, "password": "wrong-password"},
        )
    assert excinfo.value.status == 401
    assert excinfo.value.message


def test_protected_endpoint_without_token(client):
    fresh = ApiClient()
    with pytest.raises(ApiError) as excinfo:
        fresh.get("/api/auth/me")
    assert excinfo.value.status == 401


def test_connection_error_is_reported():
    bad_client = ApiClient(base_url="http://localhost:1")
    with pytest.raises(ApiError) as excinfo:
        bad_client.get("/api/health")
    assert excinfo.value.status is None
    assert "Cannot connect" in excinfo.value.message


def test_customer_role_is_restricted(client):
    """Customers must not reach admin endpoints (403 from the backend)."""
    email = f"gui_customer_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/api/auth/register",
        {"name": "GUI Customer", "email": email, "password": "Password123"},
    )

    customer = login_client(email, "Password123")

    with pytest.raises(ApiError) as excinfo:
        customer.get("/api/customers")
    assert excinfo.value.status == 403

    with pytest.raises(ApiError) as excinfo:
        customer.get("/api/reports/summary")
    assert excinfo.value.status == 403

    with pytest.raises(ApiError) as excinfo:
        customer.get("/api/audit-logs")
    assert excinfo.value.status == 403


def test_customer_never_sees_internal_notes(client, admin):
    """End-to-end check of the internal-note privacy rule using the
    exact same client the GUI uses."""
    unique = uuid.uuid4().hex[:8]

    # Customer registers and submits a complaint.
    customer_email = f"note_customer_{unique}@example.com"
    client.post(
        "/api/auth/register",
        {
            "name": "Note Customer",
            "email": customer_email,
            "password": "Password123",
        },
    )
    customer = login_client(customer_email, "Password123")
    categories = customer.get("/api/categories")
    category_id = categories[0]["id"]
    complaint = customer.post(
        "/api/complaints",
        {
            "title": "Internal note privacy test",
            "description": "Checking that customers never see notes",
            "categoryId": category_id,
        },
    )

    # Admin creates an agent and assigns the complaint.
    agent_password = "AgentPassword123"
    agent = client.post(
        "/api/agents",
        {
            "name": "Note Agent",
            "email": f"note_agent_{unique}@example.com",
            "password": agent_password,
        },
    )
    client.patch(
        f"/api/complaints/{complaint['id']}/assign",
        {"agentId": agent["id"]},
    )

    # Assigned agent posts one public comment and one internal note.
    agent_client = login_client(
        f"note_agent_{unique}@example.com", agent_password
    )
    agent_client.post(
        f"/api/complaints/{complaint['id']}/comments",
        {"content": "Public answer", "type": "PUBLIC"},
    )
    agent_client.post(
        f"/api/complaints/{complaint['id']}/comments",
        {"content": "SECRET internal investigation", "type": "INTERNAL"},
    )

    # The customer only receives the public comment.
    customer_comments = customer.get(
        f"/api/complaints/{complaint['id']}/comments"
    )
    assert len(customer_comments) == 1
    assert customer_comments[0]["type"] == "PUBLIC"
    assert "SECRET" not in str(customer_comments)

    # The agent sees both.
    agent_comments = agent_client.get(
        f"/api/complaints/{complaint['id']}/comments"
    )
    assert {c["type"] for c in agent_comments} == {"PUBLIC", "INTERNAL"}


def test_customers_cannot_create_internal_notes(client):
    """The backend must reject INTERNAL notes from customers (403)."""
    email = f"gui_internal_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/api/auth/register",
        {"name": "Try Notes", "email": email, "password": "Password123"},
    )
    customer = login_client(email, "Password123")
    categories = customer.get("/api/categories")
    complaint = customer.post(
        "/api/complaints",
        {
            "title": "Internal attempt",
            "description": "Customer tries to leave an internal note",
            "categoryId": categories[0]["id"],
        },
    )

    with pytest.raises(ApiError) as excinfo:
        customer.post(
            f"/api/complaints/{complaint['id']}/comments",
            {"content": "hidden note", "type": "INTERNAL"},
        )
    assert excinfo.value.status == 403
