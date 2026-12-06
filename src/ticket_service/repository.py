"""Ticket persistence.

The repository stores and retrieves tickets. It does not apply status rules.
"""

from __future__ import annotations

from typing import Protocol

from ticket_service.models import Ticket, TicketStatus


class DuplicateTicketError(Exception):
    """Raised when a ticket id is already stored."""

    def __init__(self, ticket_id: str) -> None:
        self.ticket_id = ticket_id
        super().__init__(f"ticket already exists: {ticket_id}")


class TicketRepository(Protocol):
    """Storage contract used by the service layer."""

    def add(self, ticket: Ticket) -> Ticket:
        """Store a new ticket. Reject an id that is already present."""
        ...

    def get(self, ticket_id: str) -> Ticket | None:
        """Return the ticket with ``ticket_id``, or ``None`` when it is missing."""
        ...

    def list_all(self) -> list[Ticket]:
        """Return every stored ticket in insertion order."""
        ...

    def filter_by_status(self, status: TicketStatus) -> list[Ticket]:
        """Return tickets whose status matches ``status``, in insertion order."""
        ...

    def update(self, ticket: Ticket) -> Ticket:
        """Replace an existing ticket. Do not insert a new id."""
        ...


class InMemoryTicketRepository:
    """Dict-backed repository for a single process."""

    def __init__(self) -> None:
        """Create an empty in-memory store."""
        self._tickets: dict[str, Ticket] = {}

    def add(self, ticket: Ticket) -> Ticket:
        """Store ``ticket``. Raise ``DuplicateTicketError`` when the id exists."""
        if ticket.ticket_id in self._tickets:
            raise DuplicateTicketError(ticket.ticket_id)
        self._tickets[ticket.ticket_id] = ticket
        return ticket

    def get(self, ticket_id: str) -> Ticket | None:
        """Return the ticket for ``ticket_id``, or ``None`` when it is missing."""
        return self._tickets.get(ticket_id)

    def list_all(self) -> list[Ticket]:
        """Return a new list of every ticket in insertion order."""
        return list(self._tickets.values())

    def filter_by_status(self, status: TicketStatus) -> list[Ticket]:
        """Return a new list of tickets whose status is ``status``."""
        return [ticket for ticket in self._tickets.values() if ticket.status == status]

    def update(self, ticket: Ticket) -> Ticket:
        """Replace the stored ticket with the same id.

        A missing id raises ``KeyError`` and is not inserted.
        """
        if ticket.ticket_id not in self._tickets:
            raise KeyError(ticket.ticket_id)
        self._tickets[ticket.ticket_id] = ticket
        return ticket
