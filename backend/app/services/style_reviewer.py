import json
from sqlalchemy.orm import Session
from app.config import settings
from app.models.chapter import GenerationLog
from app.models.style import StyleProfile
from app.engines.banned_patterns import scanner
from app.engines.style_engine import StyleEngine
from app.services.deepseek_client import deepseek


class StyleReviewer:
    def __init__(self, db: Session):
        self.db = db

    def review(self, chapter_content: str, project_id: str) -> dict:
        profile = (
            self.db.query(StyleProfile)
            .filter_by(project_id=project_id, is_default=True)
            .first()
        )

        banned_findings = []
        if StyleEngine.get_banned_patterns_enabled(profile):
            custom = StyleEngine.get_custom_banned_patterns(profile)
            if custom:
                scanner.add_custom(custom)
            banned_findings = scanner.scan(chapter_content)

        ai_review = ""
        if chapter_content.strip():
            result = deepseek.chat(
                StyleEngine.STYLE_REVIEW_PROMPT,
                f"审查以下章节正文：\n\n{chapter_content[:3000]}",
                temperature=settings.REVIEW_TEMPERATURE,
                max_tokens=settings.REVIEW_MAX_TOKENS,
            )
            ai_review = result["content"] if result["success"] else "AI审查调用失败"

        return {
            "banned_findings": banned_findings,
            "ai_review": ai_review,
            "is_clean": len(banned_findings) == 0 and ("未发现问题" in ai_review),
        }

    def attach_report_to_chapter(self, chapter, report: dict):
        chapter.revision_notes = json.dumps({
            "banned_findings": report["banned_findings"],
            "ai_review": report["ai_review"],
        }, ensure_ascii=False)

        log = GenerationLog(
            chapter_id=chapter.id,
            stage="style_review",
            prompt_snapshot=StyleEngine.STYLE_REVIEW_PROMPT,
            completion_text=report["ai_review"],
            tokens_in=0,
            tokens_out=0,
            cost=0.0,
            duration_ms=0,
            status="success",
        )
        self.db.add(log)
        self.db.commit()
