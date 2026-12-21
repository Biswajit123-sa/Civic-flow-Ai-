from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.health import router as health_router

app = FastAPI(
    title="CivicFlow AI",
    description="Agentic AI Powered Smart City Problem Solver",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    health_router,
    prefix="/api/v1",
    tags=["Health"]
)

@app.get("/")
def root():
    return {"message": "Welcome to CivicFlow AI Backend"}