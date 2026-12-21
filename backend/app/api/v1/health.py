from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
def health_check():
    return {
        "success": True,
        "message": "CivicFlow AI Backend is running!",
        "status": "healthy"
    }