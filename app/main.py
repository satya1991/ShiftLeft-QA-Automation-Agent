from fastapi import FastAPI
from app.core.logging import logger

from app.api.root import router as root_router
from app.api.health import router as health_router
from app.api import users
from app.api import auth
from app.api import jira

from app.core.config import settings


app=FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
)

logger.info("ShiftLeft QA Platform Started Successfully")

app.include_router(root_router)
app.include_router(health_router)
app.include_router(users.router)
app.include_router(auth.router)
app.include_router(jira.router)


# app=FastAPI(
#     title="ShiftLeft QA Platform",
#     description="AI Powered Shift Left Test Automation Platform",
#     version="1.0.0"
# )


# @app.get("/")
# def home():
#     return {
#         "application":"ShiftLeft QA Platform",
#         "version":"1.0.0",
#         "status":"Running"
#     }

# @app.get("/health")
# def health():
#     return{
#         "status":"Healthy"
#     }