from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import Db, require_admin
from app.models import Material, Program
from app.schemas import MaterialCreate, MaterialResponse

router = APIRouter(prefix="/materials", tags=["Materials"], dependencies=[Depends(require_admin)])


@router.post("", response_model=MaterialResponse, status_code=201)
def attach_material(payload: MaterialCreate, session: Db):
    program = session.get(Program, payload.program_id)
    if program is None:
        raise HTTPException(status_code=404, detail="Program not found")
    if program.status != "published":
        raise HTTPException(status_code=409, detail="Program must be published")
    material = Material(**payload.model_dump(exclude={"url"}), url=str(payload.url))
    session.add(material)
    session.commit()
    session.refresh(material)
    return material
