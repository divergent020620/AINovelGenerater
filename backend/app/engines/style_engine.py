import json
from pathlib import Path
from app.models.style import StyleProfile


class StyleEngine:

    WRITING_RULES = """你是资深网络小说作家，笔名「{pen_name}」。你精通{genre}类网文的写作。

写作铁律：
1. 直接进剧情，禁止"在这个世界中""随着XX的发展""众所周知"等开篇套话
2. 对话要有角色个性，不同角色用词习惯不同，禁止全员书面语
3. 句子长短交错，禁止连续3句以上结构相同的句子
4. 段落2-4句为主，偶尔一句话成段制造张力
5. 禁止"总而言之""综上所述""此外""与此同时"等作文连接词
6. 爽点直接给，不要铺垫三句话才到正题
7. 用具体动作和对话推进剧情，不要用旁白概括"""

    STYLE_REVIEW_PROMPT = """你是一位严格的网文编辑。审查以下文本，只指出以下3类问题（直接列出行号和原文，总共不超过200字）：
1. 连续3句以上结构相同的句子
2. 角色对话风格雷同（多个角色说话像一个调）
3. 明显的AI套话痕迹（"在这个世界中""然而XX并不知道""与此同时""总而言之""不禁XX起来"等）

不需要总结，直接列出问题。如果没有发现问题就说"未发现问题"。
注意：你的任务是找出问题，而不是评价写作好坏。"""

    @staticmethod
    def load_presets() -> list[dict]:
        path = Path(__file__).parent.parent.parent / "resources" / "style_presets.json"
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return []

    @staticmethod
    def build_writing_instructions(profile: StyleProfile | None, genre: str, pen_name: str) -> str:
        base = StyleEngine.WRITING_RULES.format(pen_name=pen_name, genre=genre)
        if profile and profile.rules_json:
            try:
                rules = json.loads(profile.rules_json)
            except (json.JSONDecodeError, TypeError):
                rules = profile.rules_json if isinstance(profile.rules_json, dict) else {}
            extras = []
            if rules.get("tone"):
                extras.append(f"文风基调：{rules['tone']}")
            if rules.get("dialogue_rules"):
                extras.append(f"对话规则：{rules['dialogue_rules']}")
            if rules.get("sentence_rules"):
                extras.append(f"句式规则：{rules['sentence_rules']}")
            if rules.get("custom_instructions"):
                extras.append(f"额外要求：{rules['custom_instructions']}")
            if extras:
                base += "\n\n风格专项要求：\n" + "\n".join(extras)
            if rules.get("banned_patterns_enabled") and rules.get("banned_patterns"):
                bp_list = rules["banned_patterns"]
                base += f"\n\n绝对禁止使用以下词语或句式：{', '.join(bp_list)}"
        return base

    @staticmethod
    def get_banned_patterns_enabled(profile: StyleProfile | None) -> bool:
        if not profile or not profile.rules_json:
            return True
        try:
            rules = json.loads(profile.rules_json)
        except (json.JSONDecodeError, TypeError):
            return True
        return rules.get("banned_patterns_enabled", True)

    @staticmethod
    def get_custom_banned_patterns(profile: StyleProfile | None) -> list[tuple[str, str]]:
        if not profile or not profile.rules_json:
            return []
        try:
            rules = json.loads(profile.rules_json)
        except (json.JSONDecodeError, TypeError):
            return []
        patterns = rules.get("banned_patterns", [])
        if isinstance(patterns, list):
            return [(p, "自定义禁用词") if isinstance(p, str) else (p[0], p[1]) for p in patterns]
        return []
