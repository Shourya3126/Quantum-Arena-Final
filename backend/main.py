"""
Qarena API — main application entry point.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.parse import router as parse_router
from app.routes.subjects import router as subjects_router
from app.routes.topics import router as topics_router
from app.routes.subtopics import router as subtopics_router
from app.routes.questions import router as questions_router
from app.routes.blueprints import router as blueprints_router
from app.routes.exams import router as exams_router

app = FastAPI(
    title="Qarena API",
    description="AI-powered university exam paper generation system",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(parse_router)
app.include_router(subjects_router)
app.include_router(topics_router)
app.include_router(subtopics_router)
app.include_router(questions_router)
app.include_router(blueprints_router)
app.include_router(exams_router)


@app.get("/health")
async def health():
    return {"status": "ok", "version": "0.2.0"}
