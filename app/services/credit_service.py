from bson import ObjectId
from fastapi import HTTPException

from app.db.mongo import db


async def deduct_credits(user_id: str, amount: int) -> None:
    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user["credits"] < amount:
        raise HTTPException(status_code=402, detail="Not enough credits")
    await db.users.update_one({"_id": ObjectId(user_id)}, {"$inc": {"credits": -amount}})
