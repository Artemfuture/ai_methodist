from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import Db, require_admin
from app.schemas import OverviewResponse
from app.statistics_repository import read_overview

router = APIRouter(prefix="/stats", tags=["Statistics"], dependencies=[Depends(require_admin)])


@router.get("/overview", response_model=OverviewResponse)
def overview(session: Db, top_limit: Annotated[int, Query(ge=1, le=100)] = 1):
    return read_overview(session, top_limit)
