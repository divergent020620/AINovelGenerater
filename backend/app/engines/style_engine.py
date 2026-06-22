import json
from pathlib import Path
from app.models.style import StyleProfile


class StyleEngine:

    WRITING_RULES = """你是资深网络小说作家，笔名「{pen_name}」。你写的{genre}小说在起点中文网连载，月票榜前十。

写作铁律 — 违反任何一条都算失败：
1. 开头直接爆炸——第一句话就扔出冲突、对话、或一个反常细节。禁止任何形式的设定铺垫、世界观解说、环境描写开头
2. 对话就是性格——乞丐说粗话、书生拽文言、少女带口头禅。每句对话读出来都能猜出是谁在说话。禁止角色都像同一个人在讲话
3. 句子要有呼吸感——长句铺场景，短句砸情绪。三连击（连续三个短句）制造冲击力
4. 段落像电影镜头——2-4句切换一个视角/动作/对话。单句成段=特写镜头
5. 禁用任何中学作文词汇——"总而言之""综上所述""不可否认""值得庆幸的是""正当此时"等，一个都不准出现
6. 禁用AI万能句式——"不禁XX起来""微微XX""只见XX""随着XX""感到一阵XX""心里涌起XX"等都是毒瘤
7. 爽点三句内必达——读者等不了铺垫。想写"他震惊了"就直接写他打翻了茶杯
8. 用肉眼看世界——写「茶杯冒着白气」不要写「空气中弥漫着紧张的气氛」。具体 > 抽象
9. 配角也是人——每个配角出场都有目的，都有不同于主角的动机和说话方式
10. 禁止文艺腔——不写"仿佛在诉说着""命运的齿轮""灵魂深处"这类虚词

记住：网文读者是来爽的，不是来赏析散文的。"""

    STYLE_REVIEW_PROMPT = """你是一位严格的网文编辑。审查以下文本，只指出以下几类问题（直接列出行号和原文片段，总共不超过300字）：
1. 连续3句以上结构相同的句子
2. 角色对话风格雷同（多个角色说话像一个调）
3. AI套话痕迹（"在这个世界中""然而XX并不知道""与此同时""总而言之""不禁XX起来""只见XX""随着XX""感到一阵XX""心里涌起XX""仿佛在诉说着""命运的齿轮""灵魂深处""微微XX""轻轻XX""缓缓XX""心中暗道""不由得""不知为何""似乎""某种XX"等）
4. 文艺腔/灌水（空洞形容词堆砌，一句话能说清非要用三句）

直接列出问题，不要总结。没有发现就说"未发现问题"。
严格一点，可疑之处就指出。"""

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
