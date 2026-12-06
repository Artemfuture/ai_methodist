from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy import select

from app import examples
from app.api.dependencies import Db, require_admin
from app.models import Program
from app.schemas import ProgramCreate, ProgramResponse

router = APIRouter(prefix="/programs", tags=["Programs"], dependencies=[Depends(require_admin)])


@router.post("", response_model=ProgramResponse, status_code=201)
def create_program(payload: ProgramCreate, session: Db):
    program = Program(**payload.model_dump(), status="draft")
    session.add(program)
    session.commit()
    session.refresh(program)
    return program


@router.put(
    "/{program_id}/publish",
    response_model=ProgramResponse,
    responses={200: {"content": {"application/json": {"example": examples.PUBLISHED_PROGRAM}}}},
)
def publish_program(
    program_id: Annotated[
        str,
        Path(
            examples=["prg_draft_12_14"],
            description="ID программы. В seed это готовый к публикации черновик.",
        ),
    ],
    session: Db,
):
    program = session.scalar(select(Program).where(Program.id == program_id).with_for_update())
    if program is None:
        raise HTTPException(status_code=404, detail="Program not found")
    if program.status == "published":
        raise HTTPException(status_code=409, detail="Program already published")
    missing = [
        field
        for field in ("scenario", "safety_instructions", "description")
        if not getattr(program, field).strip()
    ]
    if missing:
        raise HTTPException(status_code=400, detail={"missing_fields": missing})
    program.status = "published"
    session.commit()
    session.refresh(program)
    return program
