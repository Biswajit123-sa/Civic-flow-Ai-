
from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.database import engine
from app.routes import auth,issues

app = FastAPI(
    title="CivicFlow AI",
    description="Agentic AI Powered Civic Issue Management System",
    version="1.0.0"
)

app.include_router(auth.router)
app.include_router(issues.router)

@app.get("/")
def home():
    return {"message": "CivicFlow AI is running successfully"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/db-test")
def database_test():
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))

        return {
            "status": "connected",
            "database": "PostgreSQL",
            "result": result.scalar_one()
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="PostgreSQL connection failed"
        )
