from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.dependencies.auth import current_user_id
from app.schemas.common import ResumeOut
from app.services.resume_service import get_resume_by_id, parse_and_summarize_resume
from app.utils.serializers import to_jsonable


router = APIRouter(prefix="/resume", tags=["resume"])


@router.post("/upload", response_model=ResumeOut)
async def upload_resume(
    file: UploadFile = File(...),
    user_id: str = Depends(current_user_id),
):
    file_bytes = await file.read()
    resume = await parse_and_summarize_resume(user_id=user_id, file_name=file.filename, file_bytes=file_bytes)
    return to_jsonable(resume)


@router.get("/{resume_id}", response_model=ResumeOut)
async def get_resume(resume_id: str, user_id: str = Depends(current_user_id)):
    resume = await get_resume_by_id(resume_id)
    if str(resume["user_id"]) != user_id:
        raise HTTPException(status_code=403, detail="Forbidden")
    return to_jsonable(resume)
