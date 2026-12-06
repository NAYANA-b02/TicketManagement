
# Project Instructions

## Project Overview
Build a modular Python ticket management service layer for the Day 9 FS01 practical lab.

## Technology Stack
- Python 3.11 or later
- pytest for automated testing
- pytest-cov for code coverage
- Python standard library for application implementation

## Project Structure
- Application code must be inside `src/ticket_service/`.
- Automated tests must be inside `tests/`.
- Supporting documentation must be inside `docs/`.
- Keep modules focused and avoid unnecessary files.

## Development Commands
- Create virtual environment: `python -m venv .venv`
- Activate environment: `.\.venv\Scripts\Activate.ps1`
- Install test dependencies: `python -m pip install pytest pytest-cov`
- Run tests: `python -m pytest`
- Run tests with coverage: `python -m pytest --cov=ticket_service --cov-report=term-missing`
- View project structure: `tree /F`
- Install dependencies: `uv sync`
- Run tests: `uv run pytest -v`
- Run tests with coverage: `uv run pytest --cov=ticket_service --cov-report=term-missing`
## Coding Conventions
- Follow PEP 8.
- Use meaningful names and type hints.
- Use dataclasses where appropriate.
- Keep business logic in the service layer.
- Keep data access in the repository layer.
- Avoid unnecessary external dependencies.
- Handle invalid input with clear exceptions.

## Ticket Status Rules
- Define allowed ticket statuses explicitly.
- Validate every status update.
- Reject transitions that are not permitted.
- Do not silently accept invalid status values.

## Testing Guidelines
- Write tests for normal and invalid scenarios.
- Include tests for invalid status transitions.
- Aim for at least 80% code coverage.
- Run the complete test suite after implementation changes.

## AI Agent Guidelines
- Review the implementation plan before generating code.
- Modify only files within the approved project scope.
- Explain design decisions and edge cases.
- Review diffs before accepting changes.
- Do not introduce dependencies without justification.
