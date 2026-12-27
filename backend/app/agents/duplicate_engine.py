
import math

from sqlalchemy import func, cast
from geoalchemy2 import Geography

from app.models import CivicIssue
from app.agents.semantic_engine import calculate_similarity


def find_duplicate_issues(
    db,
    description: str,
    category: str,
    latitude: float,
    longitude: float,
    radius_meters: float = 100
):
    if (
        not math.isfinite(latitude)
        or not math.isfinite(longitude)
        or not -90 <= latitude <= 90
        or not -180 <= longitude <= 180
    ):
        raise ValueError("Invalid coordinates")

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
        func.lower(CivicIssue.category) == category.strip().lower(),
        CivicIssue.status.notin_(["resolved", "rejected"]),
        func.ST_DWithin(
            CivicIssue.location,
            search_location,
            radius_meters
        )
    ).order_by(distance).all()

    matches = []

    for issue, distance_meters in results:
        similarity = calculate_similarity(
            description,
            issue.description
        )

        if similarity >= 0.60:
            matches.append({
                "id": issue.id,
                "title": issue.title,
                "description": issue.description,
                "category": issue.category,
                "status": issue.status,
                "priority": issue.priority,
                "latitude": issue.latitude,
                "longitude": issue.longitude,
                "image_url": issue.image_url,
                "user_id": issue.user_id,
                "distance_meters": round(float(distance_meters), 2),
                "similarity": similarity
            })

    return matches
