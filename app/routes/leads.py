import csv
from io import StringIO

from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.db.mongo import db
from app.dependencies.auth import current_user_id
from app.schemas.common import LeadsOut
from app.utils.serializers import to_jsonable


router = APIRouter(prefix="/leads", tags=["leads"])


@router.post("/upload", response_model=LeadsOut)
async def upload_leads(file: UploadFile = File(...), user_id: str = Depends(current_user_id)):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    raw = (await file.read()).decode("utf-8", errors="ignore")
    reader = csv.reader(StringIO(raw))

    emails: list[str] = []
    for row in reader:
        if not row:
            continue
        value = row[0].strip()
        if "@" in value:
            emails.append(value)

    if not emails:
        raise HTTPException(status_code=400, detail="No valid emails found")

    doc = {"user_id": ObjectId(user_id), "emails": emails}
    result = await db.leads.insert_one(doc)
    doc["_id"] = result.inserted_id
    return to_jsonable(doc)
