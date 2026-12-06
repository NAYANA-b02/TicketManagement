"""Ticket business rules.

Status changes are validated here, then persisted as a replacement ticket.
A rejected update never writes to the repository.
"""

from __future__ import annotations

from dataclasses import replace

from ticket_service.models import Ticket, TicketStatus
from ticket_service.repository import TicketRepository

ALLOWED_TRANSITIONS: dict[TicketStatus, TicketStatus] = {
    TicketStatus.OPEN: TicketStatus.IN_PROGRESS,
    TicketStatus.IN_PROGRESS: TicketStatus.RESOLVED,
    TicketStatus.RESOLVED: TicketStatus.CLOSED,
}


class TicketNotFoundError(Exception):
    """Raised when a ticket id is not in the repository."""

    def __init__(self, ticket_id: str) -> None:
        self.ticket_id = ticket_id
        super().__init__(f"ticket not found: {ticket_id}")


class InvalidStatusTransitionError(Exception):
    """Raised when a status change is not in the allowed map."""

    def __init__(
        self,
        ticket_id: str,
        current_status: TicketStatus,
        new_status: TicketStatus,
    ) -> None:
        self.ticket_id = ticket_id
        self.current_status = current_status
        self.new_status = new_status
        super().__init__(
            f"cannot change ticket {ticket_id} from {current_status} to {new_status}"
        )


class TicketService:
    """Create, list, filter, and advance tickets."""

    def __init__(self, repository: TicketRepository) -> None:
        self._repository = repository

    def create_ticket(self, title: str, description: str) -> Ticket:
        """Create an OPEN ticket and store it."""
        ticket = Ticket.create(title, description)
        return self._repository.add(ticket)

    def list_tickets(self) -> list[Ticket]:
        """Return every stored ticket in insertion order."""
        return self._repository.list_all()

    def filter_tickets(self, status: TicketStatus) -> list[Ticket]:
        """Return tickets with ``status``.

        ``status`` must be a ``TicketStatus``. Other values are rejected
        before the repository is queried.
        """
        if not isinstance(status, TicketStatus):
            raise ValueError("status must be a TicketStatus")
        return self._repository.filter_by_status(status)

    def update_ticket_status(self, ticket_id: str, new_status: TicketStatus) -> Ticket:
        """Move a ticket to ``new_status`` when that transition is allowed.

        The stored ticket is left unchanged when the id is missing, the
        status is not a ``TicketStatus``, or the transition is not allowed.
        """
        current = self._repository.get(ticket_id)
        if current is None:
            raise TicketNotFoundError(ticket_id)
        if not isinstance(new_status, TicketStatus):
            raise ValueError("status must be a TicketStatus")

        allowed = ALLOWED_TRANSITIONS.get(current.status)
        if allowed is not new_status:
            raise InvalidStatusTransitionError(ticket_id, current.status, new_status)

        updated = replace(current, status=new_status)
        return self._repository.update(updated)
