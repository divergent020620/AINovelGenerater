import json
from sqlalchemy.orm import Session
from app.models.outline import OutlineNode
from app.models.chapter import Chapter
from app.models.project import Project
from app.services.context_builder import ContextBuilder
from app.services.draft_generator import DraftGenerator
from app.services.style_reviewer import StyleReviewer
from app.services.word_counter import WordCounter


class Harness:
    def __init__(self, db: Session):
        self.db = db

    def run(self, outline_node_id: str) -> dict:
        chapter_node = self.db.query(OutlineNode).filter_by(id=outline_node_id).first()
        if not chapter_node or chapter_node.level != "chapter":
            return {"success": False, "error": "节点不存在或不是章节级节点"}

        chapter = self.db.query(Chapter).filter_by(outline_node_id=outline_node_id).first()
        if not chapter:
            chapter = Chapter(outline_node_id=outline_node_id)
            self.db.add(chapter)
            self.db.commit()

        try:
            # Stage 1: Context
            ctx_builder = ContextBuilder(self.db)
            system_prompt, user_message = ctx_builder.build(chapter_node)

            # Stage 2: Draft
            draft_gen = DraftGenerator(self.db)
            draft_result = draft_gen.generate(chapter, system_prompt, user_message)
            if not draft_result["success"]:
                return {"success": False, "error": f"草稿生成失败: {draft_result['error']}", "stage": "draft_generate"}

            # Stage 3: Style Review
            reviewer = StyleReviewer(self.db)
            review_report = reviewer.review(chapter.content, chapter_node.project_id)
            reviewer.attach_report_to_chapter(chapter, review_report)

            # Stage 4: Word Count
            target_words = sum(
                n.target_word_count for n in
                self.db.query(OutlineNode).filter_by(parent_id=outline_node_id, level="section").all()
            )
            wc = WordCounter()
            check = wc.check(chapter.actual_word_count, target_words)

            if not check["ok"]:
                wc.adjust(chapter, target_words, self.db)
                chapter.actual_word_count = WordCounter.count(chapter.content)

            # Update revision notes with word count info
            notes = {}
            if chapter.revision_notes:
                try:
                    notes = json.loads(chapter.revision_notes)
                except json.JSONDecodeError:
                    pass
            notes["word_count"] = {
                "actual": chapter.actual_word_count,
                "target": target_words,
                "diff": chapter.actual_word_count - target_words,
            }
            chapter.revision_notes = json.dumps(notes, ensure_ascii=False)

            # Stage 5: Submit for review (or auto-approve in batch mode)
            if self._should_auto_approve(chapter_node.project_id):
                chapter.status = "approved"
                self.db.commit()
                return {"success": True, "chapter_id": chapter.id, "auto_approved": True}
            else:
                chapter.status = "in_review"
                self.db.commit()
                return {"success": True, "chapter_id": chapter.id, "status": "in_review"}

        except Exception as e:
            self.db.rollback()
            return {"success": False, "error": str(e)}

    def _should_auto_approve(self, project_id: str) -> bool:
        chapters = (
            self.db.query(Chapter)
            .join(OutlineNode, Chapter.outline_node_id == OutlineNode.id)
            .filter(OutlineNode.project_id == project_id)
            .order_by(Chapter.updated_at.desc())
            .limit(5)
            .all()
        )
        if len(chapters) < 3:
            return False
        for ch in chapters[:3]:
            if ch.status != "approved":
                return False
        return True
