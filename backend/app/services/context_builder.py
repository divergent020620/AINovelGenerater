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

        section_instructions = []
        total_words = 0
        for i, sec in enumerate(sections):
            section_instructions.append(
                f"第{i+1}节「{sec.title}」→ {sec.summary}（目标 {sec.target_word_count} 字）"
            )
            total_words += sec.target_word_count

        # Determine chapter type: first chapter of volume gets more setup
        is_first_chapter = chapter_node.sort_order == 0
        is_last_sibling = self._is_last_sibling(chapter_node)

        pacing_guide = self._build_pacing_guide(
            len(sections), total_words, is_first_chapter, is_last_sibling
        )

        system_prompt = f"""{style_instructions}

═══════════════════════════════════
  本章写作任务
═══════════════════════════════════
卷：{volume.title if volume else '无'} | 章：{chapter_node.title}
本章核心事件：{chapter_node.summary}

分为 {len(sections)} 节：
{chr(10).join(section_instructions)}

═══════════════════════════════════
  前情提要
═══════════════════════════════════
{recent_summaries if recent_summaries else '（故事开篇，无前情）'}

═══════════════════════════════════
  写作要求
═══════════════════════════════════
1. 每节是一个完整的镜头——要有具体的人物动作、对话、环境细节，不要概括
2. 用角色的眼睛看世界，写他看到的、听到的、闻到的、触碰到的
3. 对话要推动剧情或展现性格，不要写废话对话
4. {pacing_guide}
5. 每节开头用「## 节标题」标注，文末不需要额外总结
6. 总字数目标 {total_words} 字，每节控制在目标 ±20%"""

        chapter_num = self._get_chapter_number(chapter_node)
        user_message = (
            f"写《{project_obj.name if project_obj else ''}》"
            f"第{chapter_num}章「{chapter_node.title}」。"
            f"重点是：{chapter_node.summary}"
            f"{' — 作为本卷开篇，需要快速抓住读者注意力' if is_first_chapter else ''}"
            f"{' — 本章结尾留悬念，为下一章做铺垫' if not is_last_sibling else ''}"
        )

        return system_prompt, user_message

    def _build_pacing_guide(self, section_count: int, total_words: int,
                            is_first: bool, is_last: bool) -> str:
        """Generate pacing instructions based on chapter position and word count."""
        words_per_section = total_words // max(section_count, 1)
        if is_first:
            return (
                f"本章共 {section_count} 节，每节约 {words_per_section} 字。"
                "作为本卷开篇，你需要：①用具体场景快速建立世界观（不要旁白介绍）"
                "②在事件中自然交代角色关系 ③制造第一个冲突点，让读者有追下去的欲望"
            )
        if is_last:
            return (
                f"本章共 {section_count} 节，每节约 {words_per_section} 字。"
                "作为本卷收尾，你需要：①将前面积攒的冲突推向高潮 ②给出一个令人满意的阶段性结局"
                "③留下一个让读者想点下一章的钩子（悬念/反转/新威胁）"
            )
        return (
            f"本章共 {section_count} 节，每节约 {words_per_section} 字。"
            "节奏要求：第1节快速进入场景，中间节展开冲突和细节，最后一节推动剧情向前或留悬念。"
            "不要写得像流水账——放慢重要时刻，加快过渡段落。"
        )

    def _is_last_sibling(self, chapter_node) -> bool:
        count = (
            self.db.query(OutlineNode)
            .filter_by(parent_id=chapter_node.parent_id)
            .count()
        )
        return chapter_node.sort_order >= count - 1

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
