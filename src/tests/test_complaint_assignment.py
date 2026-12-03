import json
import uuid

from app_container import AppContainer
from handlers.agent_handler import AgentHandler
from handlers.assignment_handler import AssignmentHandler
from handlers.complaint_handler import ComplaintHandler
from models.complaint import Complaint
from models.Enums.complaint_status import ComplaintStatus
from exceptions.application_exception import ApplicationException
from exceptions.invalid_credentials_exception import InvalidCredentialsException

app = AppContainer()
auth = app.authentication_service
agents = AgentHandler(auth, app.agent_service)
assign = AssignmentHandler(auth, app.assignment_service)
complaints = ComplaintHandler(auth, app.complaint_service, app.complaint_query_service)


def req(token, body=None, **params):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return {
        "headers": headers,
        "body": json.dumps(body).encode() if body is not None else None,
        "path_params": params,
        "query_params": {},
    }


def call(fn, *args):
    try:
        return fn(*args)
    except ApplicationException as e:
        return e.status_code, {"message": e.message}


def check(label, ok):
    print(f"{label}: {'PASS' if ok else 'FAIL'}")


def new_complaint(customer_id, status=ComplaintStatus.SUBMITTED):
    c = Complaint(id=str(uuid.uuid4()), title="Payment issue",
                  description="Charged twice", category_id="cat",
                  customer_id=customer_id, status=status)
    return app.complaint_repository.save(c)


auth.register("Alice", "alice@example.com", "Password123")
auth.register("Bob", "bob@example.com", "Password123")
alice = auth.login("alice@example.com", "Password123").token
admin = auth.login("admin@cms.local", "Admin@12345").token
alice_cust = auth.validate_token(alice).customer_id

# ---- agent management
check("customer cannot create agent",
      call(agents.create, req(alice, {"name": "A", "email": "a1@x.com", "password": "Password123"}))[0] == 403)
s, a1 = call(agents.create, req(admin, {"name": " Agent One ", "email": "agent1@cms.local", "password": "Password123"}))
check("admin creates agent 201", s == 201 and a1["name"] == "Agent One" and a1["active"])
check("duplicate email 409",
      call(agents.create, req(admin, {"name": "X", "email": "agent1@cms.local", "password": "Password123"}))[0] == 409)
check("customer email duplicate 409",
      call(agents.create, req(admin, {"name": "X", "email": "alice@example.com", "password": "Password123"}))[0] == 409)
check("short password 400",
      call(agents.create, req(admin, {"name": "X", "email": "x@x.com", "password": "123"}))[0] == 400)
check("non-string name 400",
      call(agents.create, req(admin, {"name": 5, "email": "x@x.com", "password": "Password123"}))[0] == 400)
s, a2 = call(agents.create, req(admin, {"name": "Agent Two", "email": "agent2@cms.local", "password": "Password123"}))

t1 = auth.login("agent1@cms.local", "Password123").token
me = auth.validate_token(t1)
check("agent login carries agent_id", me.agent_id == a1["id"] and me.role.value == "AGENT")

check("admin lists agents", len(call(agents.get_all, req(admin))[1]) == 2)
check("agent cannot list agents", call(agents.get_all, req(t1))[0] == 403)
check("agent views self", call(agents.get_by_id, req(t1, agentId=a1["id"]))[0] == 200)
check("agent cannot view another agent", call(agents.get_by_id, req(t1, agentId=a2["id"]))[0] == 403)
check("unknown agent 404", call(agents.get_by_id, req(admin, agentId="nope"))[0] == 404)
check("update name",
      call(agents.update, req(admin, {"name": "Renamed", "email": "hack@x.com"}, agentId=a1["id"]))[1]["name"] == "Renamed")
check("update empty name 400", call(agents.update, req(admin, {"name": " "}, agentId=a1["id"]))[0] == 400)
check("agent cannot update", call(agents.update, req(t1, {"name": "Z"}, agentId=a1["id"]))[0] == 403)

# ---- assign
c1 = new_complaint(alice_cust)
cid = c1.id
check("customer cannot assign", call(assign.assign, req(alice, {"agentId": a1["id"]}, complaintId=cid))[0] == 403)
check("agent cannot assign", call(assign.assign, req(t1, {"agentId": a1["id"]}, complaintId=cid))[0] == 403)
check("unknown complaint 404", call(assign.assign, req(admin, {"agentId": a1["id"]}, complaintId="nope"))[0] == 404)
check("unknown agent 404", call(assign.assign, req(admin, {"agentId": "nope"}, complaintId=cid))[0] == 404)
check("missing agentId 400", call(assign.assign, req(admin, {}, complaintId=cid))[0] == 400)

before = c1.updated_at
s, body = call(assign.assign, req(admin, {"agentId": a1["id"]}, complaintId=cid))
check("assign 200, status unchanged",
      s == 200 and body["assignedAgentId"] == a1["id"] and body["status"] == "SUBMITTED")
check("updatedAt bumped", app.complaint_repository.find_by_id(cid).updated_at > before)
check("same agent again 409", call(assign.assign, req(admin, {"agentId": a1["id"]}, complaintId=cid))[0] == 409)
check("reassign 200", call(assign.assign, req(admin, {"agentId": a2["id"]}, complaintId=cid))[1]["assignedAgentId"] == a2["id"])

hist = app.history_repository.find_by_complaint_id(cid)
check("history: 2 ASSIGNMENT records with prev/new",
      len(hist) == 2 and hist[0].previous_value is None and hist[0].new_value == a1["id"]
      and hist[1].previous_value == a1["id"] and hist[1].new_value == a2["id"]
      and all(h.change_type.value == "ASSIGNMENT" and h.actor_user_id for h in hist))
check("2 assigned events", sum(type(e).__name__ == "ComplaintAssignedEvent" for e in app.event_publisher.events) == 2)

# ---- status guards
for st, code in [(ComplaintStatus.CLOSED, 409), (ComplaintStatus.REJECTED, 409), (ComplaintStatus.RESOLVED, 409)]:
    c = new_complaint(alice_cust, st)
    s, b = call(assign.assign, req(admin, {"agentId": a1["id"]}, complaintId=c.id))
    check(f"assign {st.value} -> {code}", s == code)
check("closed message differs from resolved",
      "closed" in call(assign.assign, req(admin, {"agentId": a1["id"]}, complaintId=new_complaint(alice_cust, ComplaintStatus.CLOSED).id))[1]["message"].lower())

# ---- agent role guard
user_a1 = app.user_repository.find_by_id(app.agent_repository.find_by_id(a1["id"]).user_id)
user_a1.role = type(user_a1.role).CUSTOMER
check("non-AGENT role 400", call(assign.assign, req(admin, {"agentId": a1["id"]}, complaintId=new_complaint(alice_cust).id))[0] == 400)
user_a1.role = type(user_a1.role).AGENT

# ---- workload
c3 = new_complaint(alice_cust, ComplaintStatus.IN_PROGRESS)
call(assign.assign, req(admin, {"agentId": a2["id"]}, complaintId=c3.id))
c4 = new_complaint(alice_cust, ComplaintStatus.IN_PROGRESS)
call(assign.assign, req(admin, {"agentId": a2["id"]}, complaintId=c4.id))
c4.status = ComplaintStatus.RESOLVED  # finished work leaves the active count
s, w = call(agents.get_workload, req(admin, agentId=a2["id"]))
check("workload counts active vs total", s == 200 and w == {"agentId": a2["id"], "activeComplaints": 2, "totalAssigned": 3})
check("agent sees own workload", call(agents.get_workload, req(t1, agentId=a1["id"]))[0] == 200)
check("agent cannot see other workload", call(agents.get_workload, req(t1, agentId=a2["id"]))[0] == 403)
check("customer cannot see workload", call(agents.get_workload, req(alice, agentId=a2["id"]))[0] == 403)

# ---- unassign
check("customer cannot unassign", call(assign.unassign, req(alice, complaintId=cid))[0] == 403)
s, b = call(assign.unassign, req(admin, complaintId=cid))
check("unassign 200, agent removed, status kept", s == 200 and b["assignedAgentId"] is None and b["status"] == "SUBMITTED")
check("complaint still exists", app.complaint_repository.find_by_id(cid) is not None)
check("unassign again 409", call(assign.unassign, req(admin, complaintId=cid))[0] == 409)
check("unassign resolved 409", call(assign.unassign, req(admin, complaintId=c4.id))[0] == 409)
check("history grew on unassign",
      app.history_repository.find_by_complaint_id(cid)[-1].new_value is None
      and len(app.history_repository.find_by_complaint_id(cid)) == 3)
check("unassigned event", any(type(e).__name__ == "ComplaintUnassignedEvent" for e in app.event_publisher.events))

# ---- deactivation
check("deactivate bad value 400", call(agents.update_status, req(admin, {"active": "no"}, agentId=a2["id"]))[0] == 400)
check("agent cannot deactivate", call(agents.update_status, req(t1, {"active": False}, agentId=a2["id"]))[0] == 403)
t2 = auth.login("agent2@cms.local", "Password123").token
s, b = call(agents.update_status, req(admin, {"active": False}, agentId=a2["id"]))
check("deactivate 200", s == 200 and b["active"] is False)
check("deactivated agent token revoked", not app.token_repository.exists(t2))
try:
    auth.login("agent2@cms.local", "Password123")
    check("deactivated agent cannot log in", False)
except InvalidCredentialsException:
    check("deactivated agent cannot log in", True)
check("inactive agent cannot receive 409",
      call(assign.assign, req(admin, {"agentId": a2["id"]}, complaintId=new_complaint(alice_cust).id))[0] == 409)
check("inactive agent keeps complaints",
      len(app.complaint_repository.find_by_assigned_agent_id(a2["id"])) == 2)
s, lst = call(complaints.get_agent_complaints, req(admin, agentId=a2["id"]))
check("admin still lists inactive agent's complaints", s == 200 and lst["totalElements"] == 2)
check("reactivate 200", call(agents.update_status, req(admin, {"active": True}, agentId=a2["id"]))[1]["active"] is True)
check("reactivated agent logs in", auth.login("agent2@cms.local", "Password123").token is not None)

types = [e.event_type for e in app.audit_event_repository.find_all()]
check("audit events", all(t in types for t in ("AGENT_CREATED", "AGENT_UPDATED", "AGENT_DEACTIVATED", "AGENT_REACTIVATED")))
check("agent response has no password data",
      "password" not in json.dumps(call(agents.get_by_id, req(admin, agentId=a1["id"]))[1]).lower())
