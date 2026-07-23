from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.logging import logger

from app.api.root import router as root_router
from app.api.health import router as health_router
from app.api import users
from app.api import auth
from app.api import jira
from app.api.story import router as story_router
from app.api.workflow import router as workflow_router
from app.api.reviews import router as reviews_router

app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger.info("ShiftLeft QA Platform Started Successfully")

app.include_router(root_router)
app.include_router(health_router)
app.include_router(users.router)
app.include_router(auth.router)
app.include_router(jira.router)
app.include_router(story_router)
app.include_router(workflow_router)
app.include_router(reviews_router)
