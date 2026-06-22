from datetime import datetime
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    genre: str = Field(default="")
    description: str = Field(default="")
    pen_name: str = Field(default="佚名")


class ProjectUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    genre: str | None = None
    description: str | None = None
    pen_name: str | None = None
    status: str | None = None


class ProjectOut(BaseModel):
    id: str
    name: str
    genre: str
    description: str
    pen_name: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProjectListOut(BaseModel):
    id: str
    name: str
    genre: str
    status: str
    total_chapters: int = 0
    approved_chapters: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ModelSettingsUpdate(BaseModel):
    draft_temperature: float = 0.8
    draft_max_tokens: int = 16384
    draft_top_p: float = 0.95
    draft_frequency_penalty: float = 0.1
    review_temperature: float = 0.3
    review_max_tokens: int = 4096
    suggest_temperature: float = 0.7
    suggest_max_tokens: int = 32768
    model: str = "deepseek-chat"
    thinking_mode: bool = False
    thinking_budget: int = 16000
    reasoning_effort: str = "high"
