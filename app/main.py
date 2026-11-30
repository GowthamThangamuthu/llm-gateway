from fastapi import FastAPI
from app.config import settings
from app.routers.health import router as health_router
from app.routers.generate import router as generate_router

app = FastAPI(title=settings.app_name, debug=settings.debug)

app.include_router(health_router)
app.include_router(generate_router)
