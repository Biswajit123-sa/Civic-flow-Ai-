from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.sql import func
from app.database import Base # type: ignore
from geoalchemy2 import Geography

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    role = Column(String(20), default="citizen")


class CivicIssue(Base):
    __tablename__ = "civic_issues"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(100))
    status = Column(String(50), default="pending")
    priority = Column(String(50), default="medium")
    latitude = Column(String(50))
    longitude = Column(String(50))
    location = Column(
    Geography(geometry_type="POINT", srid=4326),
    nullable=True
)
    image_url = Column(String(255))
    user_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())