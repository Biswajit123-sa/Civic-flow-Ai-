
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from geoalchemy2.elements import WKTElement
import math
from geoalchemy2 import Geography
from sqlalchemy import func, cast
from app.schemas import NearbyIssueResponse

from app.database import get_db
from app.models import CivicIssue, User
from app.schemas import IssueCreate, IssueResponse, IssueStatusUpdate
from app.dependencies import get_current_user, get_current_admin

router = APIRouter(prefix="/issues", tags=["Civic Issues"])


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
        except ValueError:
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
        category=issue_data.category,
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


@router.get("/", response_model=list[IssueResponse])
def get_all_issues(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    issues = db.query(CivicIssue).order_by(
        CivicIssue.created_at.desc()
    ).all()

    return issues


@router.get("/my-issues", response_model=list[IssueResponse])
def get_my_issues(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    issues = db.query(CivicIssue).filter(
        CivicIssue.user_id == current_user.id
    ).order_by(
        CivicIssue.created_at.desc()
    ).all()

    return issues


@router.patch("/{issue_id}/status", response_model=IssueResponse)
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


@router.get("/{issue_id}", response_model=IssueResponse)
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

@router.get("/nearby", response_model=list[NearbyIssueResponse])
def get_nearby_issues(
    latitude: float,
    longitude: float,
    radius: float = 500,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not -90 <= latitude <= 90:
        raise HTTPException(status_code=400, detail="Invalid latitude")

    if not -180 <= longitude <= 180:
        raise HTTPException(status_code=400, detail="Invalid longitude")

    if not 0 < radius <= 50000:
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
        issue_data = NearbyIssueResponse.model_validate(issue)
        issue_data.distance_meters = round(distance_meters, 2)
        nearby_issues.append(issue_data)

    return nearby_issues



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

