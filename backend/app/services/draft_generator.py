import re
from sqlalchemy.orm import Session
from app.models.chapter import Chapter, GenerationLog
from app.services.deepseek_client import deepseek


class DraftGenerator:
    def __init__(self, db: Session):
        self.db = db

    def generate(self, chapter: Chapter, system_prompt: str, user_message: str, **model_params) -> dict:
        chapter.status = "drafting"
        self.db.commit()

        result = deepseek.chat(system_prompt, user_message, **model_params)

        log = GenerationLog(
            chapter_id=chapter.id,
            stage="draft_generate",
            prompt_snapshot=f"system:\n{system_prompt}\n\nuser:\n{user_message}",
            completion_text=result["content"],
            tokens_in=result["tokens_in"],
            tokens_out=result["tokens_out"],
            cost=self._estimate_cost(result["tokens_in"], result["tokens_out"]),
            duration_ms=result["duration_ms"],
            status="success" if result["success"] else "error",
            error_message=result.get("error") or "",
        )
        self.db.add(log)

        if result["success"]:
            chapter.content = result["content"]
            chapter.actual_word_count = self._count_chinese_chars(result["content"])
            chapter.generation_version += 1
        else:
            chapter.status = "planned"

        self.db.commit()
        return {"success": result["success"], "error": result.get("error")}

    @staticmethod
    def _count_chinese_chars(text: str) -> int:
        return len(re.findall(r"[一-鿿]", text))

    @staticmethod
    def _estimate_cost(tokens_in: int, tokens_out: int) -> float:
        price_in = 1.0 / 1_000_000
        price_out = 2.0 / 1_000_000
        return (tokens_in * price_in + tokens_out * price_out)
