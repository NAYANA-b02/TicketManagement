"""Ticket domain models."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from uuid import uuid4


class TicketStatus(StrEnum):
    """Allowed ticket statuses."""

    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


@dataclass(frozen=True, slots=True)
class Ticket:
    """Immutable support ticket.

    Status changes produce a new instance via ``dataclasses.replace``.
    """

    ticket_id: str
    title: str
    description: str
    status: TicketStatus
    created_at: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.ticket_id, str) or not self.ticket_id.strip():
            raise ValueError("ticket_id must be a non-empty string")
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("title must be a non-empty string")
        if not isinstance(self.description, str) or not self.description.strip():
            raise ValueError("description must be a non-empty string")
        if not isinstance(self.status, TicketStatus):
            raise ValueError("status must be a TicketStatus")
        if not isinstance(self.created_at, datetime) or self.created_at.tzinfo is None:
            raise ValueError("created_at must be a timezone-aware datetime")

        object.__setattr__(self, "ticket_id", self.ticket_id.strip())
        object.__setattr__(self, "title", self.title.strip())
        object.__setattr__(self, "description", self.description.strip())

    @classmethod
    def create(cls, title: str, description: str) -> Ticket:
        """Build a new ticket in the OPEN status with a unique UTC timestamp."""
        return cls(
            ticket_id=str(uuid4()),
            title=title,
            description=description,
            status=TicketStatus.OPEN,
            created_at=datetime.now(timezone.utc),
        )
