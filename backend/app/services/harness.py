import json
from sqlalchemy.orm import Session
from app.models.outline import OutlineNode
from app.models.chapter import Chapter, GenerationLog
from app.models.project import Project
from app.services.context_builder import ContextBuilder
from app.services.draft_generator import DraftGenerator
from app.services.style_reviewer import StyleReviewer
from app.services.word_counter import WordCounter
from app.services.deepseek_client import deepseek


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

    def run_stream(self, outline_node_id: str):
        chapter_node = self.db.query(OutlineNode).filter_by(id=outline_node_id).first()
        if not chapter_node or chapter_node.level != "chapter":
            yield f"data: {json.dumps({'type': 'error', 'message': '节点不存在'})}\n\n"
            return

        chapter = self.db.query(Chapter).filter_by(outline_node_id=outline_node_id).first()
        if not chapter:
            chapter = Chapter(outline_node_id=outline_node_id)
            self.db.add(chapter)
            self.db.commit()

        try:
            # Stage 1: Context
            ctx_builder = ContextBuilder(self.db)
            system_prompt, user_message = ctx_builder.build(chapter_node)
            yield f"data: {json.dumps({'type': 'stage', 'stage': 'context'})}\n\n"

            # Stage 2: Draft — streaming
            yield f"data: {json.dumps({'type': 'stage', 'stage': 'drafting'})}\n\n"

            chapter.status = "drafting"
            self.db.commit()

            full_content = ""
            for chunk in deepseek.chat_stream(system_prompt, user_message, temperature=0.8):
                full_content += chunk
                yield f"data: {json.dumps({'type': 'chunk', 'text': chunk})}\n\n"

            chapter.content = full_content
            chapter.actual_word_count = WordCounter.count(full_content)
            chapter.generation_version += 1

            log = GenerationLog(
                chapter_id=chapter.id,
                stage="draft_generate",
                prompt_snapshot=f"system:\n{system_prompt}\n\nuser:\n{user_message}",
                completion_text=full_content,
                status="success",
            )
            self.db.add(log)
            self.db.commit()

            yield f"data: {json.dumps({'type': 'stage', 'stage': 'draft_done', 'word_count': chapter.actual_word_count})}\n\n"

            # Stage 3: Style Review
            yield f"data: {json.dumps({'type': 'stage', 'stage': 'reviewing'})}\n\n"

            reviewer = StyleReviewer(self.db)
            review_report = reviewer.review(chapter.content, chapter_node.project_id)
            reviewer.attach_report_to_chapter(chapter, review_report)

            yield f"data: {json.dumps({'type': 'review', 'banned_findings': review_report['banned_findings'], 'ai_review': review_report['ai_review']})}\n\n"

            # Stage 4: Word Count
            yield f"data: {json.dumps({'type': 'stage', 'stage': 'counting'})}\n\n"

            target_words = sum(
                n.target_word_count for n in
                self.db.query(OutlineNode).filter_by(parent_id=outline_node_id, level="section").all()
            )
            wc = WordCounter()
            check = wc.check(chapter.actual_word_count, target_words)

            if not check["ok"]:
                wc.adjust(chapter, target_words, self.db)
                chapter.actual_word_count = WordCounter.count(chapter.content)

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

            # Stage 5: Submit
            if self._should_auto_approve(chapter_node.project_id):
                chapter.status = "approved"
                self.db.commit()
                yield f"data: {json.dumps({'type': 'done', 'chapter_id': chapter.id, 'auto_approved': True})}\n\n"
            else:
                chapter.status = "in_review"
                self.db.commit()
                yield f"data: {json.dumps({'type': 'done', 'chapter_id': chapter.id, 'auto_approved': False})}\n\n"

        except Exception as e:
            self.db.rollback()
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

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
