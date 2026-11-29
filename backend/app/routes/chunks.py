from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.chunk import ChunkRead
from app.services import chunk_service

router = APIRouter(tags=["Handbooks"])


@router.get("/handbooks/{handbook_id}/chunks", response_model=list[ChunkRead])
def search_handbook_chunks(
    handbook_id: int,
    q: str | None = Query(None, max_length=200, description="Words that must all appear"),
    page: str | None = Query(None, max_length=10, description="Printed page number, e.g. 13 or iv"),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return chunk_service.search_chunks(db, handbook_id, q, page, limit)