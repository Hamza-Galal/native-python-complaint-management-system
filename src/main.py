
from routing.router import Router
from servers.http_server_manager import HTTPServerManager
from handlers.complaint_workflow_handler import ComplaintWorkflowHandler
from handlers.health_handler import HealthHandler
from handlers.auth_handler import AuthHandler
from handlers.customer_handler import CustomerHandler
from handlers.category_handler import CategoryHandler
from handlers.complaint_handler import ComplaintHandler
from handlers.agent_handler import AgentHandler
from handlers.assignment_handler import AssignmentHandler
from handlers.audit_log_handler import AuditLogHandler
from handlers.notification_handler import NotificationHandler
from handlers.resolution_handler import ResolutionHandler
from handlers.feedback_handler import FeedbackHandler
from handlers.comment_handler import CommentHandler
from handlers.priority_sla_handler import PrioritySlaHandler
from handlers.report_handler import ReportHandler
from app_container import AppContainer

from exceptions.internal_server_exception import InternalServerException


def main():
    router = Router()

    # Initialize application dependencies
    app_container = AppContainer()

    # Initialize authentication handler
    auth_handler = AuthHandler(
        app_container.authentication_service
    )

    # Public endpoints
    router.register(
        "GET",
        "/api/health",
        HealthHandler.handle
    )

    router.register(
        "POST",
        "/api/auth/register",
        auth_handler.register
    )

    router.register(
        "POST",
        "/api/auth/login",
        auth_handler.login
    )

    # Protected authentication endpoints
    router.register(
        "GET",
        "/api/auth/me",
        auth_handler.get_current_user
    )

    router.register(
        "POST",
        "/api/auth/logout",
        auth_handler.logout
    )

    # Customer endpoints
    customer_handler = CustomerHandler(
        app_container.authentication_service,
        app_container.customer_service
    )

    router.register("GET", "/api/customers", customer_handler.get_all)
    router.register("GET", "/api/customers/<customerId>", customer_handler.get_by_id)
    router.register("PUT", "/api/customers/<customerId>", customer_handler.update)
    router.register("PATCH", "/api/customers/<customerId>/status", customer_handler.update_status)

    # Category endpoints
    category_handler = CategoryHandler(
        app_container.authentication_service,
        app_container.category_service
    )

    router.register("POST", "/api/categories", category_handler.create)
    router.register("GET", "/api/categories", category_handler.get_all)
    router.register("GET", "/api/categories/<categoryId>", category_handler.get_by_id)
    router.register("PUT", "/api/categories/<categoryId>", category_handler.update)
    router.register("PATCH", "/api/categories/<categoryId>/status", category_handler.update_status)

    # Complaint endpoints
    complaint_handler = ComplaintHandler(
        app_container.authentication_service,
        app_container.complaint_service,
        app_container.complaint_query_service
    )

    router.register("POST", "/api/complaints", complaint_handler.create)
    router.register("GET", "/api/complaints", complaint_handler.get_all)

    priority_sla_handler = PrioritySlaHandler(
        app_container.authentication_service,
        app_container.priority_service,
        app_container.sla_service
    )

    # Register the fixed overdue path before the generic complaint ID path.
    router.register(
        "GET",
        "/api/complaints/overdue",
        priority_sla_handler.get_overdue
    )

    router.register(
        "PATCH",
        "/api/complaints/<complaintId>/priority",
        priority_sla_handler.update_priority
    )

    router.register(
        "GET",
        "/api/complaints/<complaintId>/sla",
        priority_sla_handler.get_sla
    )

    router.register("GET", "/api/complaints/<complaintId>", complaint_handler.get_by_id)
    router.register("GET", "/api/customers/<customerId>/complaints", complaint_handler.get_customer_complaints)
    router.register("GET", "/api/agents/<agentId>/complaints", complaint_handler.get_agent_complaints)

    # Comment endpoints
    comment_handler = CommentHandler(
        app_container.authentication_service,
        app_container.comment_service
    )

    router.register(
        "POST",
        "/api/complaints/<complaintId>/comments",
        comment_handler.create
    )

    router.register(
        "GET",
        "/api/complaints/<complaintId>/comments",
        comment_handler.get_by_complaint_id
    )

    # Agent endpoints
    agent_handler = AgentHandler(
        app_container.authentication_service,
        app_container.agent_service
    )

    router.register("POST", "/api/agents", agent_handler.create)
    router.register("GET", "/api/agents", agent_handler.get_all)
    router.register("GET", "/api/agents/<agentId>", agent_handler.get_by_id)
    router.register("PUT", "/api/agents/<agentId>", agent_handler.update)
    router.register("PATCH", "/api/agents/<agentId>/status", agent_handler.update_status)
    router.register("GET", "/api/agents/<agentId>/workload", agent_handler.get_workload)

    # Assignment endpoints
    assignment_handler = AssignmentHandler(
        app_container.authentication_service,
        app_container.assignment_service
    )

    router.register("PATCH", "/api/complaints/<complaintId>/assign", assignment_handler.assign)
    router.register("PATCH", "/api/complaints/<complaintId>/unassign", assignment_handler.unassign)

    # Complaint workflow endpoints
    workflow_handler = ComplaintWorkflowHandler(
        app_container.authentication_service,
        app_container.complaint_workflow_service
    )

    router.register("PATCH", "/api/complaints/<complaintId>/status", workflow_handler.update_status)
    router.register("GET", "/api/complaints/<complaintId>/history", workflow_handler.get_history)
    router.register("PATCH", "/api/complaints/<complaintId>/priority", workflow_handler.update_priority)

    # Resolution and feedback endpoints
    resolution_handler = ResolutionHandler(
        app_container.authentication_service,
        app_container.resolution_service
    )

    router.register("POST", "/api/complaints/<complaintId>/resolve", resolution_handler.resolve)
    router.register("POST", "/api/complaints/<complaintId>/reopen", resolution_handler.reopen)
    router.register("POST", "/api/complaints/<complaintId>/close", resolution_handler.close)

    feedback_handler = FeedbackHandler(
        app_container.authentication_service,
        app_container.feedback_service
    )

    router.register(
        "POST",
        "/api/complaints/<complaintId>/feedback",
        feedback_handler.submit
    )

    # Audit log and notification endpoints
    audit_log_handler = AuditLogHandler(
        app_container.authentication_service,
        app_container.audit_log_service
    )

    router.register("GET", "/api/audit-logs", audit_log_handler.get_all)

    notification_handler = NotificationHandler(
        app_container.authentication_service,
        app_container.notification_service
    )

    router.register("GET", "/api/notifications", notification_handler.get_all)
    router.register(
        "PATCH",
        "/api/notifications/<notificationId>/read",
        notification_handler.mark_read
    )
    report_handler = ReportHandler(
        app_container.authentication_service,
        app_container.report_service
    )

    router.register("GET", "/api/reports/summary", report_handler.get_summary)
    router.register("GET", "/api/reports/by-priority", report_handler.get_by_priority)
    router.register("GET", "/api/reports/by-category", report_handler.get_by_category)
    router.register("GET", "/api/reports/agent-performance", report_handler.get_agent_performance)
    router.register("GET", "/api/reports/date-range", report_handler.get_by_date_range)
    
    server_manager = HTTPServerManager(
        router,
        host="localhost",
        port=8880
    )

    try:
        server_manager.start()

    except KeyboardInterrupt:
        print("\n Shutting Down HTTP server")

    except InternalServerException as exception:
        print(f"Server Startup failed: {exception.message}")

    finally:
        server_manager.stop()


if __name__ == "__main__":
    main()
