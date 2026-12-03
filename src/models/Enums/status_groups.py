from models.Enums.complaint_status import ComplaintStatus

# Statuses in which a complaint still counts as open work.
ACTIVE_STATUSES = frozenset({
    ComplaintStatus.SUBMITTED,
    ComplaintStatus.UNDER_REVIEW,
    ComplaintStatus.IN_PROGRESS,
    ComplaintStatus.WAITING_FOR_CUSTOMER,
    ComplaintStatus.REOPENED,
})

# Final statuses: the complaint can no longer change.
FINAL_STATUSES = frozenset({
    ComplaintStatus.CLOSED,
    ComplaintStatus.REJECTED,
})
