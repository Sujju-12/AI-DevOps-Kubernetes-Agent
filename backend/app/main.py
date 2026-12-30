from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from backend.app.api.routes import router
from backend.app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting AI Kubernetes Agent")
    yield
    logger.info("Stopping AI Kubernetes Agent")


app = FastAPI(
    title="AI Kubernetes Agent",
    version="0.1.0",
    description="Read-only Kubernetes evidence collection and local LLM diagnosis.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
