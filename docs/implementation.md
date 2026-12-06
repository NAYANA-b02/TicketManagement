# Ticket Management Service

Modular ticket service for the Day 9 FS01 practical lab. Application code uses the Python standard library. Tests use pytest and pytest-cov.

## Architecture

Business rules live in the service. Storage lives in the repository. A ticket cannot be changed in place.

- `TicketStatus` is a `StrEnum` with `OPEN`, `IN_PROGRESS`, `RESOLVED`, and `CLOSED`.
- `Ticket` is a frozen, slotted dataclass. Fields are `ticket_id`, `title`, `description`, `status`, and `created_at`.
- `Ticket.create` assigns a UUID string, a timezone-aware UTC timestamp, and `OPEN`. Blank titles and descriptions are rejected. Direct construction also requires a non-empty id, a `TicketStatus`, and a timezone-aware timestamp.
- `TicketRepository` is the storage protocol. `InMemoryTicketRepository` keeps tickets in a dict, preserves insertion order, and returns new lists from list and filter. `add` raises `DuplicateTicketError` for an id that is already stored. `update` replaces an existing id and raises `KeyError` instead of inserting a missing one.
- `TicketService` creates, lists, filters, and advances tickets. It depends on `TicketRepository`, not on the dict.

Status changes use `dataclasses.replace`, so `ticket_id` and `created_at` stay the same. The service loads the ticket, checks the new status, and writes only after the transition is allowed. A missing ticket, a non-enum status, or a rejected transition leaves the stored object unchanged.

## Status transitions

Allowed changes:

- `OPEN` to `IN_PROGRESS`
- `IN_PROGRESS` to `RESOLVED`
- `RESOLVED` to `CLOSED`

Same-status updates, skipped states, reversals, and any move out of `CLOSED` raise `InvalidStatusTransitionError`. An unknown id raises `TicketNotFoundError`. A value that is not a `TicketStatus` raises `ValueError` before the repository is queried or updated.

## Layout

- `src/ticket_service/models.py` — status enum and ticket model
- `src/ticket_service/repository.py` — protocol and in-memory store
- `src/ticket_service/service.py` — transition rules and service API
- `tests/test_service.py` — model, repository, and service tests

## Commands

Install dependencies:

```text
uv sync
```

Run tests:

```text
uv run pytest -v
```

Run tests with coverage:

```text
uv run pytest --cov=ticket_service --cov-report=term-missing
```
