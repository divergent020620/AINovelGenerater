from sqlalchemy.orm import Session
from app.models.outline import OutlineNode
from app.models.project import Project
from app.models.style import StyleProfile
from app.engines.style_engine import StyleEngine


class ContextBuilder:
    def __init__(self, db: Session):
        self.db = db

    def build(self, chapter_node: OutlineNode) -> tuple[str, str]:
        project_id = chapter_node.project_id
        project_obj = self.db.query(Project).filter_by(id=project_id).first()

        volume = self.db.query(OutlineNode).filter_by(id=chapter_node.parent_id).first()

        sections = (
            self.db.query(OutlineNode)
            .filter_by(parent_id=chapter_node.id, level="section")
            .order_by(OutlineNode.sort_order)
            .all()
        )

        style_profile = (
            self.db.query(StyleProfile)
            .filter_by(project_id=project_id, is_default=True)
            .first()
        )

        recent_summaries = self._get_recent_summaries(chapter_node)

        style_instructions = StyleEngine.build_writing_instructions(
            style_profile,
            project_obj.genre if project_obj else "",
            project_obj.pen_name if project_obj else "佚名",
        )

        section_list = []
        total_words = 0
        for sec in sections:
            section_list.append(
                f"· {sec.title}：{sec.summary}（目标 ~{sec.target_word_count} 字）"
            )
            total_words += sec.target_word_count

        system_prompt = f"""{style_instructions}

本次写作任务：
- 卷：{volume.title if volume else '无'}
- 章：{chapter_node.title}（{chapter_node.summary}）
- 本章分为 {len(sections)} 节，每节要点如下：
{chr(10).join(section_list)}
- 前情提要（近3章概要）：{recent_summaries if recent_summaries else '（此为最前章节，无前情提要）'}

重要：严格按照每节要点来写，在每节开头用「## {sections[0].title if sections else '第一节'}」格式标注节标题。总字数目标：{total_words} 字。每节字数分别控制在各自目标 ±20%。"""

        user_message = f"请开始创作《{project_obj.name if project_obj else ''}》第{self._get_chapter_number(chapter_node)}章：{chapter_node.title}。直接输出正文，不要任何开场白或结束语。"

        return system_prompt, user_message

    def _get_recent_summaries(self, chapter_node: OutlineNode, count: int = 3) -> str:
        same_level = (
            self.db.query(OutlineNode)
            .filter(
                OutlineNode.parent_id == chapter_node.parent_id,
                OutlineNode.sort_order < chapter_node.sort_order,
            )
            .order_by(OutlineNode.sort_order.desc())
            .limit(count)
            .all()
        )
        summaries = [f"第{n.sort_order+1}章 {n.title}：{n.summary}" for n in reversed(same_level)]
        return "\n".join(summaries) if summaries else ""

    def _get_chapter_number(self, node: OutlineNode) -> int:
        count = (
            self.db.query(OutlineNode)
            .filter(
                OutlineNode.parent_id == node.parent_id,
                OutlineNode.sort_order <= node.sort_order,
            )
            .count()
        )
        return count
