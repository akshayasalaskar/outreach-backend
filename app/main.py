from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.routes.auth import router as auth_router
from app.routes.email import router as email_router
from app.routes.leads import router as leads_router
from app.routes.resume import router as resume_router


settings = get_settings()
app = FastAPI(title=settings.app_name, debug=settings.app_debug)

_allow_origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix=settings.api_prefix)
app.include_router(resume_router, prefix=settings.api_prefix)
app.include_router(leads_router, prefix=settings.api_prefix)
app.include_router(email_router, prefix=settings.api_prefix)


@app.get("/health")
async def health():
    return {"status": "ok"}
