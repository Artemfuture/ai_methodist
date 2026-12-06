"""One SQL statement provides a consistent snapshot, without material JOIN fan-out."""

from sqlalchemy import func, select, true
from sqlalchemy.orm import Session

from app.domain.statistics import ProgramUsage, calculate_overview
from app.models import Program, TeachingSession, User


def read_overview(session: Session, top_limit: int = 1) -> dict:
    counts = select(
        select(func.count()).select_from(Program).scalar_subquery().label("programs_total"),
        select(func.count())
        .select_from(Program)
        .where(Program.status == "published")
        .scalar_subquery()
        .label("programs_published"),
        select(func.count())
        .select_from(User)
        .where(User.is_admin.is_(False))
        .scalar_subquery()
        .label("specialists_total"),
    ).subquery()
    usage = (
        select(
            TeachingSession.program_id,
            func.count().label("sessions"),
            func.sum(TeachingSession.participants_count).label("participants"),
        )
        .group_by(TeachingSession.program_id)
        .subquery()
    )
    rows = (
        session.execute(select(counts, usage).select_from(counts.outerjoin(usage, true())))
        .mappings()
        .all()
    )
    totals = rows[0]
    return calculate_overview(
        programs_total=totals["programs_total"],
        programs_published=totals["programs_published"],
        specialists_total=totals["specialists_total"],
        usage=[
            ProgramUsage(row["program_id"], row["sessions"], row["participants"])
            for row in rows
            if row["program_id"] is not None
        ],
        top_limit=top_limit,
    )
