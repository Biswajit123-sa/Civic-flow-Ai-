
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=100)


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str

    model_config = ConfigDict(from_attributes=True)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str


class IssueCreate(BaseModel):
    title: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=10)
    category: Optional[str] = None
    latitude: Optional[str] = None
    longitude: Optional[str] = None
    image_url: Optional[str] = None


class IssueResponse(BaseModel):
    id: int
    title: str
    description: str
    category: Optional[str] = None
    status: str
    priority: str
    latitude: Optional[str] = None
    longitude: Optional[str] = None
    image_url: Optional[str] = None
    user_id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class NearbyIssueResponse(IssueResponse):
    distance_meters: float

class IssueStatusUpdate(BaseModel):
    status: str



class DuplicateCheckRequest(BaseModel):
    category: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=10, max_length=2000)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    radius_meters: float = Field(default=100, gt=0, le=50000)


class DuplicateMatchResponse(IssueResponse):
    distance_meters: float


class DuplicateCheckResponse(BaseModel):
    is_duplicate: bool
    message: str
    matches: list[DuplicateMatchResponse]


class ComplaintClassificationRequest(BaseModel):
    description: str = Field(min_length=10, max_length=2000)


class ComplaintClassificationResponse(BaseModel):
    category: str
    confidence: float

class PriorityPredictionRequest(BaseModel):
    description: str = Field(
        min_length=10,
        max_length=2000
    )


class PriorityPredictionResponse(BaseModel):
    priority: str
    confidence: float


class CivicAnalysisRequest(BaseModel):
    description: str = Field(
        min_length=10,
        max_length=2000
    )
    latitude: Optional[float] = Field(
        default=None,
        ge=-90,
        le=90
    )
    longitude: Optional[float] = Field(
        default=None,
        ge=-180,
        le=180
    )
    radius_meters: float = Field(
        default=100,
        gt=0,
        le=50000
    )

