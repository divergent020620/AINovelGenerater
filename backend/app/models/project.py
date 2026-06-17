import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, Enum, DateTime
from app.database import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    genre = Column(String(100), nullable=False, default="")
    description = Column(Text, nullable=False, default="")
    pen_name = Column(String(100), nullable=False, default="佚名")
    status = Column(Enum("planning", "writing", "completed"), nullable=False, default="planning")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
