import json
import uuid
from datetime import datetime, timezone

from app_container import AppContainer
from handlers.agent_handler import AgentHandler
from handlers.assignment_handler import AssignmentHandler
from handlers.complaint_workflow_handler import ComplaintWorkflowHandler
from handlers.resolution_handler import ResolutionHandler
from handlers.comment_handler import CommentHandler
from handlers.audit_log_handler import AuditLogHandler
from handlers.notification_handler import NotificationHandler
from handlers.priority_sla_handler import PrioritySlaHandler
from models.complaint import Complaint
from events.complaint_resolved_event import ComplaintResolvedEvent
from exceptions.application_exception import ApplicationException

app = AppContainer()
auth = app.authentication_service
agents = AgentHandler(auth, app.agent_service)
assign = AssignmentHandler(auth, app.assignment_service)
workflow = ComplaintWorkflowHandler(auth, app.complaint_workflow_service)
resolution = ResolutionHandler(auth, app.resolution_service)
comments = CommentHandler(auth, app.comment_service)
audit = AuditLogHandler(auth, app.audit_log_service)
notes = NotificationHandler(auth, app.notification_service)
prio = PrioritySlaHandler(auth, app.priority_service, app.sla_service)


def req(token, body=None, query=None, **params):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return {"headers": headers,
            "body": json.dumps(body).encode() if body is not None else None,
            "path_params": params, "query_params": query or {}}


def call(fn, *a):
    try:
        return fn(*a)
    except ApplicationException as e:
        return e.status_code, {"message": e.message}


def check(label, ok):
    print(f"{label}: {'PASS' if ok else 'FAIL'}")


def mine(token, **q):
    return call(notes.get_all, req(token, query=q))[1]["content"]


# ---- setup
alice_user = auth.register("Alice", "alice@example.com", "Password123")
auth.register("Bob", "bob@example.com", "Password123")
alice = auth.login("alice@example.com", "Password123").token
bob = auth.login("bob@example.com", "Password123").token
admin = auth.login("admin@cms.local", "Admin@12345").token
s, a1 = call(agents.create, req(admin, {"name": "Agent One", "email": "agent1@cms.local", "password": "Password123"}))
agent = auth.login("agent1@cms.local", "Password123").token

c = app.complaint_repository.save(Complaint(
    id=str(uuid.uuid4()), title="Payment issue", description="Charged twice",
    category_id="cat", customer_id=alice_user.customer_id))
cid = c.id

# ---- audit events from non-complaint actions reach the audit log
logs = call(audit.get_all, req(admin))[1]["content"]
actions = [l["action"] for l in logs]
check("register/login/agent audit logs exist",
      all(a in actions for a in ("USER_REGISTERED", "USER_LOGGED_IN", "AGENT_CREATED")))
check("audit log has required fields",
      all(k in logs[0] for k in ("id", "actorUserId", "actorRole", "action", "entityType", "entityId", "timestamp", "details")))
ag = [l for l in logs if l["action"] == "AGENT_CREATED"][0]
check("agent log: ADMIN actor, AGENT entity with id",
      ag["actorRole"] == "ADMIN" and ag["entityType"] == "AGENT" and ag["entityId"] == a1["id"])
try:
    auth.login("alice@example.com", "wrongpass")
except ApplicationException:
    pass
fl = [l for l in call(audit.get_all, req(admin, query={"size": "100"}))[1]["content"] if l["action"] == "USER_LOGIN_FAILED"]
check("failed login recorded", len(fl) == 1 and fl[0]["actorRole"] == "CUSTOMER")

# ---- assignment -> agent notified, audit logged
call(assign.assign, req(admin, {"agentId": a1["id"]}, complaintId=cid))
n = mine(agent)
check("agent notified on assignment", len(n) == 1 and n[0]["type"] == "COMPLAINT_ASSIGNED" and n[0]["complaintId"] == cid and n[0]["read"] is False)
check("customer not notified on assignment", mine(alice) == [])

# ---- status change -> customer notified
call(workflow.update_status, req(agent, {"status": "UNDER_REVIEW"}, complaintId=cid))
call(workflow.update_status, req(agent, {"status": "IN_PROGRESS"}, complaintId=cid))
n = mine(alice)
check("customer notified on status change (newest first)",
      len(n) == 2 and n[0]["type"] == "STATUS_CHANGED" and "IN_PROGRESS" in n[0]["message"])

# ---- comments
before = len(mine(alice))
call(comments.create, req(agent, {"content": "SECRET internal text", "type": "INTERNAL"}, complaintId=cid))
check("internal note notifies nobody", len(mine(alice)) == before and len(mine(agent)) == 1)
call(comments.create, req(agent, {"content": "We are looking into it", "type": "PUBLIC"}, complaintId=cid))
n = mine(alice)
check("staff public comment notifies customer", len(n) == before + 1 and n[0]["type"] == "NEW_PUBLIC_COMMENT")
call(comments.create, req(alice, {"content": "Thanks", "type": "PUBLIC"}, complaintId=cid))
n = mine(agent)
check("customer public comment notifies agent", len(n) == 2 and n[0]["type"] == "NEW_PUBLIC_COMMENT")

# ---- resolve -> customer notified + audit, exactly one notification
before = len(mine(alice))
call(resolution.resolve, req(agent, {"resolutionDetails": "Refunded"}, complaintId=cid))
n = mine(alice)
check("resolve notifies customer once", len(n) == before + 1 and n[0]["type"] == "COMPLAINT_RESOLVED")

# ---- reopen -> assigned agent notified
before = len(mine(agent))
call(resolution.reopen, req(alice, {"reason": "Not refunded"}, complaintId=cid))
n = mine(agent)
check("reopen notifies assigned agent", len(n) == before + 1 and n[0]["type"] == "COMPLAINT_REOPENED")

# reopen with no agent -> admins
c2 = app.complaint_repository.save(Complaint(
    id=str(uuid.uuid4()), title="Other", description="x", category_id="cat",
    customer_id=alice_user.customer_id))
from models.Enums.complaint_status import ComplaintStatus
c2.status = ComplaintStatus.RESOLVED
c2.resolved_at = datetime.now(timezone.utc)
before = len(mine(admin))
call(resolution.reopen, req(alice, {"reason": "again"}, complaintId=c2.id))
check("reopen without agent notifies ADMINs", len(mine(admin)) == before + 1)

# ---- escalation -> agent + admins
c3 = app.complaint_repository.save(Complaint(
    id=str(uuid.uuid4()), title="Late", description="x", category_id="cat",
    customer_id=alice_user.customer_id, assigned_agent_id=a1["id"],
    created_at=datetime(2020, 1, 1, tzinfo=timezone.utc)))
ba, bd = len(mine(agent)), len(mine(admin))
check("overdue lists complaint", call(prio.get_overdue, req(admin))[0] == 200)
check("escalation notifies agent and admin",
      len(mine(agent)) == ba + 1 and len(mine(admin)) == bd + 1
      and mine(agent)[0]["type"] == "COMPLAINT_ESCALATED")
call(prio.get_overdue, req(admin))
check("no duplicate escalation notifications", len(mine(agent)) == ba + 1)

# ---- notifications: privacy, read, filters, paging
n = mine(alice)
nid = n[0]["id"]
check("other user cannot mark read (403)", call(notes.mark_read, req(bob, notificationId=nid))[0] == 403)
check("unknown notification 404", call(notes.mark_read, req(alice, notificationId="nope"))[0] == 404)
check("bob sees none of alice's notifications", mine(bob) == [])
s, r = call(notes.mark_read, req(alice, notificationId=nid))
check("recipient marks read", s == 200 and r["read"] is True)
check("mark read is idempotent", call(notes.mark_read, req(alice, notificationId=nid))[0] == 200)
unread = mine(alice, unread="true")
check("unread=true filters", all(not x["read"] for x in unread) and len(unread) == len(n) - 1)
check("bad unread value 400", call(notes.get_all, req(alice, query={"unread": "maybe"}))[0] == 400)
s, page = call(notes.get_all, req(alice, query={"page": "0", "size": "2"}))
check("paged shape", s == 200 and page["size"] == 2 and len(page["content"]) == 2 and page["totalElements"] == len(n) and page["totalPages"] == -(-len(n) // 2))
check("bad page 400", call(notes.get_all, req(alice, query={"size": "0"}))[0] == 400)
check("no token 401", call(notes.get_all, req(None))[0] == 401)

# ---- audit log access, filters, paging, secrecy
check("customer cannot view audit logs (403)", call(audit.get_all, req(alice))[0] == 403)
check("agent cannot view audit logs (403)", call(audit.get_all, req(agent))[0] == 403)
s, comp = call(audit.get_all, req(admin, query={"entityType": "COMPLAINT", "size": "100"}))
check("entityType filter", s == 200 and comp["totalElements"] > 0 and all(l["entityType"] == "COMPLAINT" for l in comp["content"]))
want = {"COMPLAINT_ASSIGNED", "COMPLAINT_STATUS_CHANGED", "COMMENT_ADDED", "COMPLAINT_RESOLVED", "COMPLAINT_REOPENED", "COMPLAINT_ESCALATED"}
check("complaint audit actions recorded", want <= {l["action"] for l in comp["content"]})
check("invalid entityType 400", call(audit.get_all, req(admin, query={"entityType": "NOPE"}))[0] == 400)
s, byactor = call(audit.get_all, req(admin, query={"actorId": a1["userId"], "size": "100"}))
check("actorId filter", s == 200 and byactor["totalElements"] > 0 and all(l["actorUserId"] == a1["userId"] for l in byactor["content"]))
ts = [l["timestamp"] for l in call(audit.get_all, req(admin, query={"size": "100"}))[1]["content"]]
check("newest first", ts == sorted(ts, reverse=True))
esc = [l for l in comp["content"] if l["action"] == "COMPLAINT_ESCALATED"][0]
check("system escalation has null actor and SYSTEM role", esc["actorUserId"] is None and esc["actorRole"] == "SYSTEM")
check("paging total", call(audit.get_all, req(admin, query={"size": "3"}))[1]["size"] == 3)

blob = json.dumps(call(audit.get_all, req(admin, query={"size": "100"}))[1]).lower()
check("no password/token/internal text in audit logs",
      "password123" not in blob and "secret internal text" not in blob
      and "we are looking" not in blob and auth.token_repository is not None
      and not any(t in blob for t in [tok.token for tok in app.token_repository.tokens.values()] if hasattr(app.token_repository, "tokens")))
blobn = json.dumps(mine(alice) + mine(agent) + mine(admin)).lower()
check("no comment content in notifications", "secret internal text" not in blobn and "looking into it" not in blobn)

# ---- listener failures never break the request
def boom(event):
    raise RuntimeError("listener exploded")
app.event_publisher.subscribe(ComplaintResolvedEvent, boom)
c4 = app.complaint_repository.save(Complaint(
    id=str(uuid.uuid4()), title="T", description="d", category_id="cat",
    customer_id=alice_user.customer_id, assigned_agent_id=a1["id"],
    status=ComplaintStatus.IN_PROGRESS))
s, _ = call(resolution.resolve, req(agent, {"resolutionDetails": "done"}, complaintId=c4.id))
check("failing listener does not fail request", s == 200)

# ---- no public write endpoints for audit logs
from routing.router import Router
from exceptions.method_not_allowed_exception import MethodNotAllowedException
r = Router()
r.register("GET", "/api/audit-logs", audit.get_all)
for m in ("POST", "PUT", "PATCH", "DELETE"):
    try:
        r.dispatch(m, "/api/audit-logs", req(admin))
        check(f"{m} audit-logs -> 405", False)
    except MethodNotAllowedException:
        check(f"{m} audit-logs -> 405", True)
