import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, Integer, Enum, DateTime, ForeignKey
from app.database import Base


class OutlineNode(Base):
    __tablename__ = "outline_nodes"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_id = Column(String(36), ForeignKey("outline_nodes.id", ondelete="CASCADE"), nullable=True)
    level = Column(Enum("volume", "chapter", "section"), nullable=False)
    title = Column(String(255), nullable=False)
    summary = Column(Text, nullable=False, default="")
    sort_order = Column(Integer, nullable=False, default=0)
    target_word_count = Column(Integer, nullable=False, default=3000)
    notes = Column(Text, nullable=False, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
