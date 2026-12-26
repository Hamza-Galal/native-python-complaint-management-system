"""Session handling: keeps the auth token and the logged-in user."""

from api_client import ApiError


class Session:
    """Holds the logged-in user and keeps the client token in sync."""

    def __init__(self, client):
        self.client = client
        self.user = None

    @property
    def role(self):
        return self.user.get("role") if self.user else None

    @property
    def is_admin(self):
        return self.role == "ADMIN"

    @property
    def is_agent(self):
        return self.role == "AGENT"

    @property
    def is_customer(self):
        return self.role == "CUSTOMER"

    @property
    def dashboard_view(self):
        """Role -> dashboard view name (see main.App)."""
        return {
            "ADMIN": "admin_dashboard",
            "AGENT": "agent_dashboard",
            "CUSTOMER": "customer_dashboard",
        }.get(self.role, "customer_dashboard")

    def login(self, email, password):
        """Authenticate against POST /api/auth/login and store the token.

        Safe to call from a worker thread (no widget access).
        """
        data = self.client.post(
            "/api/auth/login",
            {"email": email, "password": password},
        )
        self.client.set_token(data["token"])
        self.user = data["user"]
        return data

    def register(self, name, email, password):
        """Create a CUSTOMER account via POST /api/auth/register.

        The backend always assigns the CUSTOMER role itself - no role
        value is ever sent from the GUI. Returns the backend response.
        Safe to call from a worker thread.
        """
        return self.client.post(
            "/api/auth/register",
            {"name": name, "email": email, "password": password},
        )

    def logout(self):
        """Call POST /api/auth/logout, then clear the local session."""
        try:
            if self.client.token:
                self.client.post("/api/auth/logout")
        except ApiError:
            pass  # A failed logout must not block the local cleanup.
        finally:
            self.clear()

    def clear(self):
        self.client.clear_token()
        self.user = None
