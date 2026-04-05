from datetime import UTC, datetime
from io import BytesIO

from bson import ObjectId
from fastapi import HTTPException
from pypdf import PdfReader

from app.db.mongo import db
from app.services.workflow_service import summarize_resume_with_graph


def extract_pdf_text(content: bytes) -> str:
    reader = PdfReader(BytesIO(content))
    chunks: list[str] = []
    for page in reader.pages:
        chunks.append(page.extract_text() or "")
    text = "\n".join(chunks).strip()
    if not text:
        raise HTTPException(status_code=400, detail="No text found in PDF")
    return text


async def save_resume(user_id: str, file_name: str, summary: str) -> dict:
    doc = {
        "user_id": ObjectId(user_id),
        "file_name": file_name,
        "file_url": f"local://resumes/{file_name}",
        "summary": summary,
        "created_at": datetime.now(UTC),
    }
    result = await db.resumes.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc


async def parse_and_summarize_resume(user_id: str, file_name: str, file_bytes: bytes) -> dict:
    text = extract_pdf_text(file_bytes)
    summary = await summarize_resume_with_graph(text)
    return await save_resume(user_id=user_id, file_name=file_name, summary=summary)


async def get_resume_by_id(resume_id: str) -> dict:
    if not ObjectId.is_valid(resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume id")
    resume = await db.resumes.find_one({"_id": ObjectId(resume_id)})
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume
