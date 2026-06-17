from datetime import datetime
from pydantic import BaseModel, Field


class OutlineNodeCreate(BaseModel):
    project_id: str
    parent_id: str | None = None
    level: str = Field(..., pattern="^(volume|chapter|section)$")
    title: str = Field(..., min_length=1, max_length=255)
    summary: str = Field(default="")
    target_word_count: int = Field(default=3000)
    notes: str = Field(default="")


class OutlineNodeUpdate(BaseModel):
    title: str | None = None
    summary: str | None = None
    target_word_count: int | None = None
    notes: str | None = None


class OutlineNodeOut(BaseModel):
    id: str
    project_id: str
    parent_id: str | None
    level: str
    title: str
    summary: str
    sort_order: int
    target_word_count: int
    notes: str
    chapter_status: str | None = None
    children: list["OutlineNodeOut"] = []

    class Config:
        from_attributes = True


class OutlineReorder(BaseModel):
    node_id: str
    new_parent_id: str | None = None
    new_sort_order: int


class OutlineSuggestRequest(BaseModel):
    description: str
    genre: str
    volume_count: int = Field(default=3)
    chapters_per_volume: int = Field(default=10)
