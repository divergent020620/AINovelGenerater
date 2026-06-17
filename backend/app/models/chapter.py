import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, Integer, Enum, DateTime, Float, ForeignKey
from app.database import Base


class Chapter(Base):
    __tablename__ = "chapters"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    outline_node_id = Column(String(36), ForeignKey("outline_nodes.id", ondelete="CASCADE"), nullable=False, unique=True)
    content = Column(Text, nullable=False, default="")
    actual_word_count = Column(Integer, nullable=False, default=0)
    status = Column(
        Enum("planned", "drafting", "in_review", "approved", "rejected"),
        nullable=False, default="planned"
    )
    generation_version = Column(Integer, nullable=False, default=0)
    retry_count = Column(Integer, nullable=False, default=0)
    revision_notes = Column(Text, nullable=False, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class GenerationLog(Base):
    __tablename__ = "generation_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    chapter_id = Column(String(36), ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False, index=True)
    stage = Column(
        Enum("context_assemble", "draft_generate", "style_review", "word_count_check"),
        nullable=False
    )
    prompt_snapshot = Column(Text, nullable=False, default="")
    completion_text = Column(Text, nullable=False, default="")
    tokens_in = Column(Integer, nullable=False, default=0)
    tokens_out = Column(Integer, nullable=False, default=0)
    cost = Column(Float, nullable=False, default=0.0)
    duration_ms = Column(Integer, nullable=False, default=0)
    status = Column(Enum("success", "error"), nullable=False, default="success")
    error_message = Column(Text, nullable=False, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
