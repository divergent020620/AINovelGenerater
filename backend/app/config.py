import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # DeepSeek API — dynamic, reads env each time
    @property
    def DEEPSEEK_API_KEY(self) -> str:
        return os.getenv("DEEPSEEK_API_KEY", "")

    @property
    def DEEPSEEK_BASE_URL(self) -> str:
        return os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1").strip()

    @property
    def DEEPSEEK_MODEL(self) -> str:
        return os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")

    # Model parameters — drafts (creative writing)
    @property
    def DRAFT_TEMPERATURE(self) -> float:
        return float(os.getenv("DRAFT_TEMPERATURE", "0.85"))

    @property
    def DRAFT_MAX_TOKENS(self) -> int:
        return int(os.getenv("DRAFT_MAX_TOKENS", "16384"))

    @property
    def DRAFT_TOP_P(self) -> float:
        return float(os.getenv("DRAFT_TOP_P", "0.9"))

    @property
    def DRAFT_FREQUENCY_PENALTY(self) -> float:
        return float(os.getenv("DRAFT_FREQUENCY_PENALTY", "0.2"))

    # Model parameters — reviews & edits (precise, conservative)
    @property
    def REVIEW_TEMPERATURE(self) -> float:
        return float(os.getenv("REVIEW_TEMPERATURE", "0.25"))

    @property
    def REVIEW_MAX_TOKENS(self) -> int:
        return int(os.getenv("REVIEW_MAX_TOKENS", "4096"))

    # Model parameters — outline suggestions (structured)
    @property
    def SUGGEST_TEMPERATURE(self) -> float:
        return float(os.getenv("SUGGEST_TEMPERATURE", "0.7"))

    @property
    def SUGGEST_MAX_TOKENS(self) -> int:
        return int(os.getenv("SUGGEST_MAX_TOKENS", "32768"))

    # Thinking / reasoning mode (for deepseek-reasoner)
    @property
    def THINKING_MODE(self) -> bool:
        return os.getenv("THINKING_MODE", "false").lower() == "true"

    @property
    def THINKING_BUDGET(self) -> int:
        return int(os.getenv("THINKING_BUDGET", "16000"))

    @property
    def REASONING_EFFORT(self) -> str:
        return os.getenv("REASONING_EFFORT", "high")

    # MySQL
    @property
    def MYSQL_HOST(self) -> str:
        return os.getenv("MYSQL_HOST", "localhost")

    @property
    def MYSQL_PORT(self) -> int:
        return int(os.getenv("MYSQL_PORT", "3306"))

    @property
    def MYSQL_USER(self) -> str:
        return os.getenv("MYSQL_USER", "root")

    @property
    def MYSQL_PASSWORD(self) -> str:
        return os.getenv("MYSQL_PASSWORD", "")

    @property
    def MYSQL_DATABASE(self) -> str:
        return os.getenv("MYSQL_DATABASE", "novel_harness")

    @property
    def database_url(self) -> str:
        return (
            f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
            "?charset=utf8mb4"
        )


settings = Settings()
