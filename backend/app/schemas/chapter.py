from datetime import datetime
from pydantic import BaseModel


class ChapterOut(BaseModel):
    id: str
    outline_node_id: str
    content: str
    actual_word_count: int
    status: str
    generation_version: int
    retry_count: int
    revision_notes: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ChapterReviewOut(BaseModel):
    chapter: ChapterOut
    title: str = ""
    target_word_count: int = 0
    word_count_diff: int = 0
    word_count_diff_pct: float = 0.0
    banned_findings: list = []
    ai_review_notes: str = ""


class ChapterContentUpdate(BaseModel):
    content: str


class GenerationLogOut(BaseModel):
    id: str
    chapter_id: str
    stage: str
    tokens_in: int
    tokens_out: int
    cost: float
    duration_ms: int
    status: str
    error_message: str = ""
    created_at: datetime

    class Config:
        from_attributes = True
