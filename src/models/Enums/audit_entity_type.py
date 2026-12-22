from enum import Enum


class AuditEntityType(Enum):
    COMPLAINT = "COMPLAINT"
    USER = "USER"
    CUSTOMER = "CUSTOMER"
    AGENT = "AGENT"
    CATEGORY = "CATEGORY"
    FEEDBACK = "FEEDBACK"
