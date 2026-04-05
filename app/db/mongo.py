from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import get_settings


settings = get_settings()
mongo_client = AsyncIOMotorClient(settings.mongo_uri)
db = mongo_client[settings.mongo_db]
