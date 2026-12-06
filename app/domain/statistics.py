"""Deterministic statistics; no HTTP, ORM, or I/O dependencies."""

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class ProgramUsage:
    program_id: str
    sessions: int
    participants: int


def calculate_overview(
    programs_total: int,
    programs_published: int,
    specialists_total: int,
    usage: Iterable[ProgramUsage],
    top_limit: int = 1,
) -> dict:
    rows = list(usage)
    ordered = sorted(rows, key=lambda row: (-row.sessions, -row.participants, row.program_id))
    return {
        "programs_total": programs_total,
        "programs_published": programs_published,
        "specialists_total": specialists_total,
        "sessions_total": sum(row.sessions for row in rows),
        "participants_total": sum(row.participants for row in rows),
        "top_programs": [
            {
                "program_id": row.program_id,
                "sessions": row.sessions,
                "participants": row.participants,
            }
            for row in ordered[:top_limit]
        ],
    }
