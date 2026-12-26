import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from models.agent import Agent
from models.auth_token import AuthToken
from models.complaint_category import ComplaintCategory
from models.customer import Customer
from models.Enums.user_role import UserRole
from models.user import User
from repositories.agent_repository import AgentRepository
from repositories.category_repository import CategoryRepository
from repositories.customer_repository import CustomerRepository
from repositories.token_repository import TokenRepository
from repositories.user_repository import UserRepository

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "complaints.db"


def connect():
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    with closing(connect()) as connection:
        connection.executescript((ROOT / "database.sql").read_text(encoding="utf-8"))


def run(sql, params=()):
    """Run one statement, commit, and return the number of changed rows."""
    with closing(connect()) as connection, connection:
        return connection.execute(sql, params).rowcount


def query(sql, params=()):
    with closing(connect()) as connection:
        return connection.execute(sql, params).fetchall()


def when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


class SqliteTable:
    """Shared CRUD. Subclasses set table, fields and to_model."""
    table = ""
    fields = ()
    select = ""

    def _values(self, item):
        values = []
        for field in self.fields:
            value = getattr(item, field)
            if isinstance(value, datetime):
                value = value.isoformat()
            elif isinstance(value, UserRole):
                value = value.value
            values.append(value)
        return values

    def _find(self, where="", params=()):
        sql = self.select or f"SELECT * FROM {self.table}"
        return [self.to_model(row) for row in query(f"{sql} {where}", params)]

    def _one(self, column, value):
        found = self._find(f"WHERE {column} = ?", (value,))
        return found[0] if found else None

    def save(self, item):
        columns = ", ".join(self.fields)
        marks = ", ".join("?" for _ in self.fields)
        key = self.fields[0]
        changes = ", ".join(f"{f} = excluded.{f}" for f in self.fields[1:])
        run(f"INSERT INTO {self.table} ({columns}) VALUES ({marks}) "
            f"ON CONFLICT({key}) DO UPDATE SET {changes}", self._values(item))
        return item

    def update(self, item):
        changes = ", ".join(f"{f} = ?" for f in self.fields[1:])
        values = self._values(item)
        count = run(f"UPDATE {self.table} SET {changes} WHERE {self.fields[0]} = ?",
                    values[1:] + values[:1])
        return item if count else None

    def find_by_id(self, item_id):
        return self._one("id", item_id)

    def find_all(self):
        return self._find()

    def delete(self, item_id):
        run(f"DELETE FROM {self.table} WHERE {self.fields[0]} = ?", (item_id,))

    def deactivate(self, item_id):
        item = self.find_by_id(item_id)
        if item is None:
            return None
        item.is_active = False
        if "updated_at" in self.fields:
            item.updated_at = datetime.now().astimezone()
        return self.update(item)


class SqliteUserRepository(SqliteTable, UserRepository):
    table = "users"
    fields = ("id", "name", "email", "password_hash", "salt", "role",
              "is_active", "created_at")
    select = ("SELECT users.*, "
              "(SELECT id FROM customers WHERE user_id = users.id) AS customer_id, "
              "(SELECT id FROM agents WHERE user_id = users.id) AS agent_id "
              "FROM users")

    def to_model(self, row):
        return User(
            id=row["id"], name=row["name"], email=row["email"],
            password_hash=row["password_hash"], salt=row["salt"],
            role=UserRole(row["role"]), is_active=bool(row["is_active"]),
            created_at=when(row["created_at"]),
            customer_id=row["customer_id"], agent_id=row["agent_id"])

    def find_by_id(self, user_id):
        return self._one("users.id", user_id)

    def find_by_email(self, email):
        return self._one("users.email", email.strip())


class SqliteTokenRepository(SqliteTable, TokenRepository):
    table = "auth_tokens"
    fields = ("token", "user_id", "created_at", "expires_at")

    def to_model(self, row):
        return AuthToken(token=row["token"], user_id=row["user_id"],
                         created_at=when(row["created_at"]),
                         expires_at=when(row["expires_at"]))

    def find_by_token(self, token):
        return self._one("token", token)

    def delete_all_by_user_id(self, user_id):
        run("DELETE FROM auth_tokens WHERE user_id = ?", (user_id,))

    def delete_expired(self, now):
        for item in self.find_all():
            if item.expires_at <= now:
                self.delete(item.token)

    def exists(self, token):
        return self.find_by_token(token) is not None


class SqliteProfileTable(SqliteTable):
    """Rows with is_active, created_at and updated_at."""
    model = None

    def to_model(self, row):
        data = dict(row)
        data["is_active"] = bool(data["is_active"])
        data["created_at"] = when(data["created_at"])
        data["updated_at"] = when(data["updated_at"])
        return self.model(**data)


class SqliteCustomerRepository(SqliteProfileTable, CustomerRepository):
    table = "customers"
    model = Customer
    fields = ("id", "user_id", "name", "email", "phone", "address",
              "is_active", "created_at", "updated_at")

    def find_by_user_id(self, user_id):
        return self._one("user_id", user_id)


class SqliteAgentRepository(SqliteProfileTable, AgentRepository):
    table = "agents"
    model = Agent
    fields = ("id", "user_id", "name", "email", "is_active",
              "created_at", "updated_at")

    def find_by_user_id(self, user_id):
        return self._one("user_id", user_id)


class SqliteCategoryRepository(SqliteProfileTable, CategoryRepository):
    table = "categories"
    model = ComplaintCategory
    fields = ("id", "name", "description", "is_active",
              "created_at", "updated_at")

    def find_by_name(self, name):
        wanted = name.strip().casefold()
        return next((c for c in self.find_all()
                     if c.name.strip().casefold() == wanted), None)