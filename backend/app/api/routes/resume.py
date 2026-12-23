from typing import List
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.config import Settings, get_settings
from app.core.rate_limit import limiter
from app.core.security import AuthenticatedUser
from app.models.placement import Resume, ResumeAnalysis
from app.schemas.placement import (
    ResumeAnalyseRequest,
    ResumeAnalysisResponse,
    ResumeDraftUpdateRequest,
    ResumeResponse,
)
from app.services import resume_service
from app.services.storage_service import StorageService
from app.utils.file_validator import MAX_RESUME_BYTES, read_upload_with_limit

router = APIRouter(prefix="/resume", tags=["Resume Analyser"])


@router.post("/upload", response_model=ResumeResponse)
@limiter.limit("15/minute")
async def upload_resume_file(
    request: Request,
    file: UploadFile = File(...),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> ResumeResponse:
    content = await read_upload_with_limit(file, MAX_RESUME_BYTES, "Resume")
    resume = resume_service.upload_resume(
        db=db,
        settings=settings,
        user_id=current_user.user_id,
        filename=file.filename or "resume.pdf",
        content=content,
        content_type=file.content_type or "application/octet-stream",
    )
    return ResumeResponse.model_validate(resume)


@router.get("/files", response_model=List[ResumeResponse])
@limiter.limit("60/minute")
def list_resumes(
    request: Request,
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[ResumeResponse]:
    rows = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.user_id)
        .order_by(Resume.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [ResumeResponse.model_validate(r) for r in rows]


@router.post("/analyse", response_model=ResumeAnalysisResponse)
@limiter.limit("15/minute")
def analyse_resume_against_jd(
    request: Request,
    payload: ResumeAnalyseRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> ResumeAnalysisResponse:
    analysis = resume_service.analyse_resume(
        db=db,
        settings=settings,
        user_id=current_user.user_id,
        resume_id=payload.resume_id,
        job_title=payload.job_title,
        company=payload.company,
        jd_text=payload.job_description_text,
    )
    return ResumeAnalysisResponse.model_validate(analysis)


@router.get("/analyses", response_model=List[ResumeAnalysisResponse])
@limiter.limit("60/minute")
def list_analyses(
    request: Request,
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[ResumeAnalysisResponse]:
    rows = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.user_id == current_user.user_id)
        .order_by(ResumeAnalysis.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [ResumeAnalysisResponse.model_validate(a) for a in rows]


@router.get("/analyses/{analysis_id}", response_model=ResumeAnalysisResponse)
@limiter.limit("60/minute")
def get_analysis(
    request: Request,
    analysis_id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> ResumeAnalysisResponse:
    analysis = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.id == analysis_id, ResumeAnalysis.user_id == current_user.user_id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    return ResumeAnalysisResponse.model_validate(analysis)


@router.patch("/analyses/{analysis_id}/draft", response_model=ResumeAnalysisResponse)
@limiter.limit("30/minute")
def update_improved_draft(
    request: Request,
    analysis_id: uuid.UUID,
    payload: ResumeDraftUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> ResumeAnalysisResponse:
    analysis = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.id == analysis_id, ResumeAnalysis.user_id == current_user.user_id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    analysis.improved_draft_text = payload.improved_draft_text
    db.commit()
    db.refresh(analysis)
    return ResumeAnalysisResponse.model_validate(analysis)


@router.get("/analyses/{analysis_id}/download")
@limiter.limit("30/minute")
def download_improved_draft_docx(
    request: Request,
    analysis_id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> Response:
    analysis = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.id == analysis_id, ResumeAnalysis.user_id == current_user.user_id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")

    docx_bytes = resume_service.build_docx_from_draft(analysis.improved_draft_text)
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="careerpath_draft_{analysis_id.hex[:8]}.docx"'},
    )


@router.delete("/{resume_id}")
@limiter.limit("20/minute")
def delete_resume(
    request: Request,
    resume_id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> dict:
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.user_id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    StorageService(settings).delete_object("resumes", resume.storage_path)
    db.delete(resume)
    db.commit()
    return {"message": "Resume deleted successfully"}
