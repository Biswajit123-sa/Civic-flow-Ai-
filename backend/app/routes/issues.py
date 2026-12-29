
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, cast
from geoalchemy2.elements import WKTElement
from geoalchemy2 import Geography, Geometry
import math

from app.agents.semantic_engine import calculate_similarity
from app.agents.classification_engine import classify_complaint
from app.agents.priority_engine import predict_priority
from app.agents.civic_workflow import analyze_complaint

from app.database import get_db
from app.models import CivicIssue, User
from app.schemas import (
    IssueCreate,
    IssueResponse,
    IssueStatusUpdate,
    NearbyIssueResponse,
    DuplicateCheckRequest,
    DuplicateMatchResponse,
    DuplicateCheckResponse,
    ComplaintClassificationRequest,
    ComplaintClassificationResponse,
    PriorityPredictionRequest,
    PriorityPredictionResponse,
    CivicAnalysisRequest
)
from app.dependencies import get_current_user, get_current_admin

router = APIRouter(prefix="/issues", tags=["Civic Issues"])


# 1. AI COMPLAINT CLASSIFICATION
@router.post(
    "/classify",
    response_model=ComplaintClassificationResponse
)
def classify_civic_complaint(
    request: ComplaintClassificationRequest,
    current_user: User = Depends(get_current_user)
):
    result = classify_complaint(request.description)

    return ComplaintClassificationResponse(
        category=result["category"],
        confidence=result["confidence"]
    )


@router.post("/predict-priority", response_model=PriorityPredictionResponse)
def predict_civic_issue_priority(
    request: PriorityPredictionRequest,
    current_user: User = Depends(get_current_user)
):
    result = predict_priority(request.description)

    return PriorityPredictionResponse(
        priority=result["priority"],
        confidence=result["confidence"]
    )


@router.post("/analyze")
def analyze_civic_issue(
    request: CivicAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if (request.latitude is None) != (request.longitude is None):
        raise HTTPException(
            status_code=400,
            detail="Both latitude and longitude must be provided together"
        )

    result = analyze_complaint(
        description=request.description,
        db=db,
        latitude=request.latitude,
        longitude=request.longitude,
        radius_meters=request.radius_meters
    )

    return {
        "description": result["description"],
        "category": result["category"],
        "category_confidence": result["category_confidence"],
        "priority": result["priority"],
        "priority_confidence": result["priority_confidence"],
        "is_duplicate": result["is_duplicate"],
        "duplicate_matches": result["duplicate_matches"],
        "department": result["department"],
        "department_reason": result["department_reason"]
    }


# 2. AI SEMANTIC DUPLICATE DETECTION
@router.post(
    "/check-duplicate",
    response_model=DuplicateCheckResponse
)
def check_duplicate_issue(
    request: DuplicateCheckRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not math.isfinite(request.latitude) or not math.isfinite(request.longitude):
        raise HTTPException(
            status_code=400,
            detail="Invalid coordinates"
        )

    search_point = func.ST_SetSRID(
        func.ST_MakePoint(
            request.longitude,
            request.latitude
        ),
        4326
    )

    search_location = cast(search_point, Geography)

    distance = func.ST_Distance(
        CivicIssue.location,
        search_location
    ).label("distance_meters")

    results = db.query(
        CivicIssue,
        distance
    ).filter(
        CivicIssue.location.isnot(None),
        func.lower(CivicIssue.category) == request.category.strip().lower(),
        CivicIssue.status.notin_(["resolved", "rejected"]),
        func.ST_DWithin(
            CivicIssue.location,
            search_location,
            request.radius_meters
        )
    ).order_by(distance).all()

    matches = []

    for issue, distance_meters in results:

        similarity = calculate_similarity(
            request.description,
            issue.description
        )

        if similarity >= 0.60:
            matches.append(
                DuplicateMatchResponse(
                    id=issue.id,
                    title=issue.title,
                    description=issue.description,
                    category=issue.category,
                    status=issue.status,
                    priority=issue.priority,
                    latitude=issue.latitude,
                    longitude=issue.longitude,
                    image_url=issue.image_url,
                    user_id=issue.user_id,
                    distance_meters=round(float(distance_meters), 2)
                )
            )

    is_duplicate = len(matches) > 0

    return DuplicateCheckResponse(
        is_duplicate=is_duplicate,
        message=(
            "Possible duplicate complaints found using AI."
            if is_duplicate
            else "No similar active complaints found."
        ),
        matches=matches
    )


# 3. CREATE A NEW CIVIC ISSUE
@router.post("/", response_model=IssueResponse, status_code=201)
def create_issue(
    issue_data: IssueCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    latitude = issue_data.latitude
    longitude = issue_data.longitude
    location = None

    if latitude is not None and longitude is not None:
        try:
            lat = float(latitude)
            lon = float(longitude)

        except (ValueError, TypeError):
            raise HTTPException(
                status_code=400,
                detail="Latitude and longitude must be valid numbers"
            )

        if not math.isfinite(lat) or not math.isfinite(lon):
            raise HTTPException(
                status_code=400,
                detail="Latitude and longitude must be finite numbers"
            )

        if not -90 <= lat <= 90 or not -180 <= lon <= 180:
            raise HTTPException(
                status_code=400,
                detail="Invalid latitude or longitude range"
            )

        location = WKTElement(
            f"POINT({lon} {lat})",
            srid=4326
        )

    elif latitude is not None or longitude is not None:
        raise HTTPException(
            status_code=400,
            detail="Both latitude and longitude are required"
        )

    new_issue = CivicIssue(
        title=issue_data.title,
        description=issue_data.description,

        # Save the citizen-confirmed category
        category=issue_data.category.strip() if issue_data.category else None,

        latitude=latitude,
        longitude=longitude,
        location=location,
        image_url=issue_data.image_url,
        user_id=current_user.id
    )

    db.add(new_issue)
    db.commit()
    db.refresh(new_issue)

    return new_issue


# 4. GET ALL CIVIC ISSUES
@router.get("/", response_model=list[IssueResponse])
def get_all_issues(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(CivicIssue).order_by(
        CivicIssue.created_at.desc()
    ).all()


# 5. GET ISSUES CREATED BY CURRENT USER
@router.get("/my-issues", response_model=list[IssueResponse])
def get_my_issues(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(CivicIssue).filter(
        CivicIssue.user_id == current_user.id
    ).order_by(
        CivicIssue.created_at.desc()
    ).all()


# 6. FIND NEARBY CIVIC ISSUES USING POSTGIS
@router.get("/nearby", response_model=list[NearbyIssueResponse])
def get_nearby_issues(
    latitude: float,
    longitude: float,
    radius: float = 500,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not math.isfinite(latitude) or not -90 <= latitude <= 90:
        raise HTTPException(
            status_code=400,
            detail="Invalid latitude"
        )

    if not math.isfinite(longitude) or not -180 <= longitude <= 180:
        raise HTTPException(
            status_code=400,
            detail="Invalid longitude"
        )

    if not math.isfinite(radius) or not 0 < radius <= 50000:
        raise HTTPException(
            status_code=400,
            detail="Radius must be between 1 and 50000 metres"
        )

    search_point = func.ST_SetSRID(
        func.ST_MakePoint(longitude, latitude),
        4326
    )

    search_location = cast(search_point, Geography)

    distance = func.ST_Distance(
        CivicIssue.location,
        search_location
    ).label("distance_meters")

    results = db.query(
        CivicIssue,
        distance
    ).filter(
        CivicIssue.location.isnot(None),
        func.ST_DWithin(
            CivicIssue.location,
            search_location,
            radius
        )
    ).order_by(
        distance
    ).all()

    nearby_issues = []

    for issue, distance_meters in results:
        issue_data = NearbyIssueResponse(
            id=issue.id,
            title=issue.title,
            description=issue.description,
            category=issue.category,
            status=issue.status,
            priority=issue.priority,
            latitude=issue.latitude,
            longitude=issue.longitude,
            image_url=issue.image_url,
            user_id=issue.user_id,
            distance_meters=round(float(distance_meters), 2)
        )

        nearby_issues.append(issue_data)

    return nearby_issues


# 7. UPDATE CIVIC ISSUE STATUS (ADMIN ONLY)
@router.patch("/{issue_id:int}/status", response_model=IssueResponse)
def update_issue_status(
    issue_id: int,
    status_data: IssueStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    allowed_statuses = [
        "pending",
        "under_review",
        "in_progress",
        "resolved",
        "rejected"
    ]

    if status_data.status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid issue status"
        )

    issue = db.query(CivicIssue).filter(
        CivicIssue.id == issue_id
    ).first()

    if not issue:
        raise HTTPException(
            status_code=404,
            detail="Civic issue not found"
        )

    issue.status = status_data.status

    db.commit()
    db.refresh(issue)

    return issue


# 8. GET A SINGLE CIVIC ISSUE BY ID
@router.get("/{issue_id:int}", response_model=IssueResponse)
def get_issue_by_id(
    issue_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    issue = db.query(CivicIssue).filter(
        CivicIssue.id == issue_id
    ).first()

    if not issue:
        raise HTTPException(
            status_code=404,
            detail="Civic issue not found"
        )

    return issue


# 9. DELETE CIVIC ISSUE
@router.delete("/{issue_id:int}")
def delete_issue(
    issue_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    issue = db.query(CivicIssue).filter(
        CivicIssue.id == issue_id
    ).first()

    if not issue:
        raise HTTPException(
            status_code=404,
            detail="Civic issue not found"
        )

    if current_user.role != "admin":
        if issue.user_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You can only delete your own complaints"
            )

        if issue.status != "pending":
            raise HTTPException(
                status_code=403,
                detail="You can only delete pending complaints"
            )

    db.delete(issue)
    db.commit()

    return {
        "message": "Civic issue deleted successfully",
        "issue_id": issue_id
    }

@router.get("/hotspots")
def get_complaint_hotspots(
    latitude: float,
    longitude: float,
    radius: float = 5000,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    if not math.isfinite(latitude) or not -90 <= latitude <= 90:
        raise HTTPException(status_code=400, detail="Invalid latitude")

    if not math.isfinite(longitude) or not -180 <= longitude <= 180:
        raise HTTPException(status_code=400, detail="Invalid longitude")

    if not math.isfinite(radius) or not 0 < radius <= 50000:
        raise HTTPException(
            status_code=400,
            detail="Radius must be between 1 and 50000 metres"
        )

    search_point = func.ST_SetSRID(
        func.ST_MakePoint(longitude, latitude),
        4326
    )

    search_location = cast(search_point, Geography)

    location_geometry = cast(CivicIssue.location, Geometry)

    projected_location = func.ST_Transform(
        location_geometry,
        3857
    )

    hotspot_center = func.ST_Transform(
        func.ST_Centroid(
            func.ST_Collect(projected_location)
        ),
        4326
    )

    results = db.query(
        CivicIssue.category,
        func.count(CivicIssue.id).label("complaint_count"),
        func.ST_Y(hotspot_center).label("latitude"),
        func.ST_X(hotspot_center).label("longitude")
    ).filter(
        CivicIssue.location.isnot(None),
        func.ST_DWithin(
            CivicIssue.location,
            search_location,
            radius
        ),
        CivicIssue.status.notin_(["resolved", "rejected"])
    ).group_by(
        CivicIssue.category
    ).having(
        func.count(CivicIssue.id) >= 3
    ).all()

    hotspots = []

    for category, count, lat, lon in results:
        hotspots.append({
            "category": category,
            "complaint_count": count,
            "latitude": float(lat),
            "longitude": float(lon)
        })

    return {
        "total_hotspot_categories": len(hotspots),
        "hotspots": hotspots
    }