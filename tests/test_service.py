"""Tests for ticket models, the in-memory repository, and the service layer."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest

from ticket_service import (
    DuplicateTicketError,
    InMemoryTicketRepository,
    InvalidStatusTransitionError,
    Ticket,
    TicketNotFoundError,
    TicketService,
    TicketStatus,
)

ALLOWED = {
    (TicketStatus.OPEN, TicketStatus.IN_PROGRESS),
    (TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED),
    (TicketStatus.RESOLVED, TicketStatus.CLOSED),
}

ILLEGAL_TRANSITIONS = [
    (current, new)
    for current in TicketStatus
    for new in TicketStatus
    if (current, new) not in ALLOWED
]


def _aware(minutes: int = 0) -> datetime:
    return datetime(2026, 1, 1, 12, minutes, tzinfo=timezone.utc)


def _ticket(
    status: TicketStatus = TicketStatus.OPEN,
    ticket_id: str = "ticket-1",
    title: str = "Printer jam",
    description: str = "The lab printer is jammed.",
    created_at: datetime | None = None,
) -> Ticket:
    return Ticket(
        ticket_id=ticket_id,
        title=title,
        description=description,
        status=status,
        created_at=created_at or _aware(),
    )


@pytest.fixture
def repository() -> InMemoryTicketRepository:
    return InMemoryTicketRepository()


@pytest.fixture
def service(repository: InMemoryTicketRepository) -> TicketService:
    return TicketService(repository)


class TestTicketModel:
    def test_create_starts_open_with_uuid_and_utc(self) -> None:
        ticket = Ticket.create("  Network outage  ", "  Floor 3 cannot reach DNS  ")

        UUID(ticket.ticket_id)
        assert ticket.status is TicketStatus.OPEN
        assert ticket.title == "Network outage"
        assert ticket.description == "Floor 3 cannot reach DNS"
        assert ticket.created_at.tzinfo is timezone.utc
        assert ticket.created_at.utcoffset() == timedelta(0)

    def test_create_generates_unique_ids(self) -> None:
        tickets = [Ticket.create(f"Title {index}", "Details") for index in range(30)]
        ids = {ticket.ticket_id for ticket in tickets}

        assert len(ids) == 30
        assert all(ticket.status is TicketStatus.OPEN for ticket in tickets)

    def test_ticket_is_frozen(self) -> None:
        ticket = _ticket()

        with pytest.raises(FrozenInstanceError):
            ticket.status = TicketStatus.IN_PROGRESS  # type: ignore[misc]

    def test_ticket_uses_slots(self) -> None:
        ticket = _ticket()

        assert hasattr(Ticket, "__slots__")
        assert "status" in Ticket.__slots__
        with pytest.raises(AttributeError):
            ticket.__dict__

    @pytest.mark.parametrize(
        ("title", "description"),
        [
            ("", "Details"),
            ("   ", "Details"),
            ("Title", ""),
            ("Title", "   "),
        ],
    )
    def test_blank_title_or_description_rejected(self, title: str, description: str) -> None:
        with pytest.raises(ValueError):
            Ticket.create(title, description)

    def test_naive_timestamp_rejected(self) -> None:
        with pytest.raises(ValueError, match="timezone-aware"):
            _ticket(created_at=datetime(2026, 1, 1, 12, 0))

    def test_empty_ticket_id_rejected(self) -> None:
        with pytest.raises(ValueError, match="ticket_id"):
            _ticket(ticket_id="   ")

    def test_non_enum_status_rejected(self) -> None:
        with pytest.raises(ValueError, match="TicketStatus"):
            Ticket(
                ticket_id="ticket-1",
                title="Title",
                description="Details",
                status="OPEN",  # type: ignore[arg-type]
                created_at=_aware(),
            )


class TestInMemoryTicketRepository:
    def test_add_get_and_list_preserve_insertion_order(
        self, repository: InMemoryTicketRepository
    ) -> None:
        first = _ticket(ticket_id="a", title="First")
        second = _ticket(ticket_id="b", title="Second", status=TicketStatus.IN_PROGRESS)

        repository.add(first)
        repository.add(second)

        assert repository.get("a") is first
        assert repository.get("missing") is None
        assert repository.list_all() == [first, second]

    def test_list_and_filter_return_copies(
        self, repository: InMemoryTicketRepository
    ) -> None:
        open_ticket = _ticket(ticket_id="a")
        closed_ticket = _ticket(ticket_id="b", status=TicketStatus.CLOSED)
        repository.add(open_ticket)
        repository.add(closed_ticket)

        listed = repository.list_all()
        listed.clear()
        filtered = repository.filter_by_status(TicketStatus.OPEN)
        filtered.clear()

        assert repository.list_all() == [open_ticket, closed_ticket]
        assert repository.filter_by_status(TicketStatus.OPEN) == [open_ticket]
        assert repository.filter_by_status(TicketStatus.CLOSED) == [closed_ticket]
        assert repository.filter_by_status(TicketStatus.RESOLVED) == []

    def test_duplicate_add_keeps_original(
        self, repository: InMemoryTicketRepository
    ) -> None:
        original = _ticket(ticket_id="same", title="Original")
        duplicate = _ticket(ticket_id="same", title="Duplicate")
        repository.add(original)

        with pytest.raises(DuplicateTicketError, match="same") as caught:
            repository.add(duplicate)

        assert caught.value.ticket_id == "same"
        assert repository.get("same") is original
        assert repository.list_all() == [original]

    def test_update_replaces_existing_ticket(
        self, repository: InMemoryTicketRepository
    ) -> None:
        original = _ticket()
        repository.add(original)
        updated = _ticket(status=TicketStatus.IN_PROGRESS)

        stored = repository.update(updated)

        assert stored is updated
        assert repository.get("ticket-1") is updated
        assert repository.get("ticket-1") is not original

    def test_update_missing_ticket_does_not_insert(
        self, repository: InMemoryTicketRepository
    ) -> None:
        missing = _ticket(ticket_id="absent")

        with pytest.raises(KeyError):
            repository.update(missing)

        assert repository.get("absent") is None
        assert repository.list_all() == []


class TestTicketService:
    def test_create_list_and_filter(self, service: TicketService) -> None:
        first = service.create_ticket("Alpha", "First issue")
        second = service.create_ticket("Beta", "Second issue")

        assert service.list_tickets() == [first, second]
        assert service.filter_tickets(TicketStatus.OPEN) == [first, second]
        assert service.filter_tickets(TicketStatus.IN_PROGRESS) == []

    def test_empty_repository_lists_nothing(self, service: TicketService) -> None:
        assert service.list_tickets() == []
        assert service.filter_tickets(TicketStatus.OPEN) == []

    def test_full_status_chain_preserves_identity_fields(
        self,
        service: TicketService,
        repository: InMemoryTicketRepository,
    ) -> None:
        created = service.create_ticket("Deploy failure", "Release 1.2 did not start")

        in_progress = service.update_ticket_status(
            created.ticket_id, TicketStatus.IN_PROGRESS
        )
        resolved = service.update_ticket_status(
            created.ticket_id, TicketStatus.RESOLVED
        )
        closed = service.update_ticket_status(created.ticket_id, TicketStatus.CLOSED)

        assert [created.status, in_progress.status, resolved.status, closed.status] == [
            TicketStatus.OPEN,
            TicketStatus.IN_PROGRESS,
            TicketStatus.RESOLVED,
            TicketStatus.CLOSED,
        ]
        assert closed.ticket_id == created.ticket_id
        assert closed.created_at == created.created_at
        assert closed.title == "Deploy failure"
        assert repository.get(created.ticket_id) is closed
        assert repository.get(created.ticket_id) is not created

    @pytest.mark.parametrize(("current", "new"), ILLEGAL_TRANSITIONS)
    def test_invalid_transition_leaves_ticket_unchanged(
        self,
        service: TicketService,
        repository: InMemoryTicketRepository,
        current: TicketStatus,
        new: TicketStatus,
    ) -> None:
        stored = _ticket(status=current, ticket_id="locked")
        repository.add(stored)

        with pytest.raises(InvalidStatusTransitionError) as caught:
            service.update_ticket_status("locked", new)

        assert caught.value.ticket_id == "locked"
        assert caught.value.current_status is current
        assert caught.value.new_status is new
        assert repository.get("locked") is stored
        assert repository.get("locked").status is current

    def test_missing_ticket_is_not_created(
        self,
        service: TicketService,
        repository: InMemoryTicketRepository,
    ) -> None:
        with pytest.raises(TicketNotFoundError, match="missing") as caught:
            service.update_ticket_status("missing", TicketStatus.IN_PROGRESS)

        assert caught.value.ticket_id == "missing"
        assert repository.list_all() == []

    @pytest.mark.parametrize("status", ["open", "OPEN", None, 1])
    def test_invalid_status_value_does_not_modify_ticket(
        self,
        service: TicketService,
        repository: InMemoryTicketRepository,
        status: object,
    ) -> None:
        stored = _ticket()
        repository.add(stored)

        with pytest.raises(ValueError, match="TicketStatus"):
            service.update_ticket_status("ticket-1", status)  # type: ignore[arg-type]

        assert repository.get("ticket-1") is stored
        assert stored.status is TicketStatus.OPEN

    @pytest.mark.parametrize("status", ["OPEN", None])
    def test_filter_rejects_non_enum_status(
        self,
        service: TicketService,
        repository: InMemoryTicketRepository,
        status: object,
    ) -> None:
        repository.add(_ticket())

        with pytest.raises(ValueError, match="TicketStatus"):
            service.filter_tickets(status)  # type: ignore[arg-type]

        assert len(repository.list_all()) == 1

    def test_create_rejects_blank_fields_without_storing(
        self,
        service: TicketService,
        repository: InMemoryTicketRepository,
    ) -> None:
        with pytest.raises(ValueError):
            service.create_ticket("  ", "Details")

        assert repository.list_all() == []
