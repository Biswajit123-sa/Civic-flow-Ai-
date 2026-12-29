
from typing import TypedDict, Optional

from sqlalchemy.orm import Session
from langgraph.graph import StateGraph, START, END

from app.agents.classification_engine import classify_complaint
from app.agents.priority_engine import predict_priority
from app.agents.duplicate_engine import find_duplicate_issues


class CivicWorkflowState(TypedDict):
    description: str
    latitude: Optional[float]
    longitude: Optional[float]
    radius_meters: float
    db: Session

    category: str
    category_confidence: float
    priority: str
    priority_confidence: float

    is_duplicate: bool
    duplicate_matches: list

    department: str
    department_reason: str


def classification_node(state: CivicWorkflowState):
    result = classify_complaint(state["description"])

    return {
        "category": result["category"],
        "category_confidence": result["confidence"]
    }


def priority_node(state: CivicWorkflowState):
    result = predict_priority(state["description"])

    return {
        "priority": result["priority"],
        "priority_confidence": result["confidence"]
    }


def duplicate_detection_node(state: CivicWorkflowState):

    if state["latitude"] is None or state["longitude"] is None:
        return {
            "is_duplicate": False,
            "duplicate_matches": []
        }

    matches = find_duplicate_issues(
        db=state["db"],
        description=state["description"],
        category=state["category"],
        latitude=state["latitude"],
        longitude=state["longitude"],
        radius_meters=state["radius_meters"]
    )

    return {
        "is_duplicate": len(matches) > 0,
        "duplicate_matches": matches
    }


def department_recommendation_node(state: CivicWorkflowState):

    department_mapping = {
        "Road Damage": (
            "Public Works Department",
            "The complaint is related to road damage or potholes."
        ),
        "Waste Management": (
            "Municipal Sanitation Department",
            "The complaint is related to garbage collection or waste disposal."
        ),
        "Water Supply": (
            "Water Supply Department",
            "The complaint is related to water supply or leakage."
        ),
        "Street Lighting": (
            "Electrical Department",
            "The complaint is related to streetlight or electrical issues."
        ),
        "Drainage": (
            "Drainage Department",
            "The complaint is related to drainage or waterlogging."
        ),
        "Public Sanitation": (
            "Public Health and Sanitation Department",
            "The complaint is related to public sanitation."
        ),
        "Traffic Management": (
            "Traffic / Transport Department",
            "The complaint is related to traffic management."
        ),
        "Other": (
            "Manual Review Required",
            "The complaint does not match a predefined civic category."
        )
    }

    category = state["category"]

    department, reason = department_mapping.get(
        category,
        ("Manual Review Required", "No matching department was found.")
    )

    return {
        "department": department,
        "department_reason": reason
    }


workflow = StateGraph(CivicWorkflowState)

workflow.add_node("classification", classification_node)
workflow.add_node("priority", priority_node)
workflow.add_node("duplicate_detection", duplicate_detection_node)
workflow.add_node("department_recommendation", department_recommendation_node)

workflow.add_edge(START, "classification")
workflow.add_edge("classification", "priority")
workflow.add_edge("priority", "duplicate_detection")
workflow.add_edge("duplicate_detection", "department_recommendation")
workflow.add_edge("department_recommendation", END)

civic_graph = workflow.compile()


def analyze_complaint(
    description: str,
    db: Session,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    radius_meters: float = 100
):
    if (latitude is None) != (longitude is None):
        raise ValueError("Both latitude and longitude must be provided together")

    initial_state: CivicWorkflowState = {
        "description": description,
        "latitude": latitude,
        "longitude": longitude,
        "radius_meters": radius_meters,
        "db": db,
        "category": "",
        "category_confidence": 0.0,
        "priority": "",
        "priority_confidence": 0.0,
        "is_duplicate": False,
        "duplicate_matches": [],
        "department": "",
        "department_reason": ""
    }

    return civic_graph.invoke(initial_state)
