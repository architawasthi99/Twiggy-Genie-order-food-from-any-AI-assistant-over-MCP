
from fastapi import FastAPI

from app.config import settings
from app.database import Base, engine
from app import models
from app.api.eval import router as eval_router
from app.api.auth import router as auth_router


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.app_name,
    version="0.1.0"
)

app.include_router(eval_router)
app.include_router(auth_router)


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}
