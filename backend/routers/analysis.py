from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_session
from schemas.analysis import AnalysisResponse
from services import analysis_service

router = APIRouter(prefix="/api", tags=["analysis"])


@router.get("/analysis", response_model=AnalysisResponse)
def get_analysis(refresh: bool = False, session: Session = Depends(get_session)):
    return analysis_service.get_analysis(session, refresh)


@router.get("/raw", response_model=AnalysisResponse)
def get_raw(session: Session = Depends(get_session)):
    return analysis_service.get_analysis(session)
