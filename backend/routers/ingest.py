from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_session
from services import ingest_service

router = APIRouter(prefix="/api", tags=["ingest"])


@router.post("/analyze")
def analyze_data(data: dict, session: Session = Depends(get_session)):
    return ingest_service.ingest_data(session, data)
