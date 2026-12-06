"""Public API for the ticket management service layer."""

from ticket_service.models import Ticket, TicketStatus
from ticket_service.repository import (
    DuplicateTicketError,
    InMemoryTicketRepository,
    TicketRepository,
)
from ticket_service.service import (
    InvalidStatusTransitionError,
    TicketNotFoundError,
    TicketService,
)

__all__ = [
    "DuplicateTicketError",
    "InMemoryTicketRepository",
    "InvalidStatusTransitionError",
    "Ticket",
    "TicketNotFoundError",
    "TicketRepository",
    "TicketService",
    "TicketStatus",
]
