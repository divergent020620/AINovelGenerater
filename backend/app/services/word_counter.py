import re
from app.config import settings
from app.models.chapter import GenerationLog
from app.services.deepseek_client import deepseek


class WordCounter:

    @staticmethod
    def count(text: str) -> int:
        return len(re.findall(r"[一-鿿]", text))

    @staticmethod
    def check(actual: int, target: int) -> dict:
        if target <= 0:
            return {"ok": True, "diff": 0, "diff_pct": 0.0}
        diff = actual - target
        diff_pct = round((diff / target) * 100, 1)
        return {
            "ok": -20 <= diff_pct <= 20,
            "diff": diff,
            "diff_pct": diff_pct,
        }

    @staticmethod
    def adjust(chapter, target_words: int, db) -> dict:
        current = WordCounter.count(chapter.content)
        diff = current - target_words
        if abs(diff) / max(target_words, 1) <= 0.20:
            return {"adjusted": False, "content": chapter.content, "actual": current}

        if diff < 0:
            system_prompt = "你是一位网文作者。在保持原有风格和剧情的基础上，为以下章节扩展内容。增加细节描写、对话、内心活动。不要改变剧情走向，只扩展丰富度。直接输出修改后的完整章节。"
        else:
            system_prompt = "你是一位网文编辑。在保持原有风格和剧情的基础上，精简以下章节。删除冗余描写、重复表述，保留核心剧情和精彩段落。直接输出精简后的完整章节。"

        user_msg = f"目标字数：{target_words}字。当前字数：{current}字。\n\n原文：\n{chapter.content}"

        result = deepseek.chat(system_prompt, user_msg, temperature=settings.REVIEW_TEMPERATURE, max_tokens=settings.REVIEW_MAX_TOKENS)
        new_content = result["content"] if result["success"] else chapter.content
        new_count = WordCounter.count(new_content)

        log = GenerationLog(
            chapter_id=chapter.id,
            stage="word_count_check",
            prompt_snapshot=system_prompt,
            completion_text=new_content if result["success"] else "",
            tokens_in=result["tokens_in"],
            tokens_out=result["tokens_out"],
            cost=0.0,
            duration_ms=result["duration_ms"],
            status="success" if result["success"] else "error",
            error_message=result.get("error") or "",
        )
        db.add(log)

        if result["success"]:
            chapter.content = new_content
            chapter.actual_word_count = new_count
            db.commit()
            return {"adjusted": True, "content": new_content, "actual": new_count}

        return {"adjusted": False, "content": chapter.content, "actual": current, "error": result.get("error")}
