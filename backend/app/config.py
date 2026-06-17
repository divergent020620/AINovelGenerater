import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # DeepSeek API
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_BASE_URL: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1").strip()
    DEEPSEEK_MODEL: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    # Model parameters — drafts (creative writing)
    DRAFT_TEMPERATURE: float = float(os.getenv("DRAFT_TEMPERATURE", "0.8"))
    DRAFT_MAX_TOKENS: int = int(os.getenv("DRAFT_MAX_TOKENS", "4096"))
    DRAFT_TOP_P: float = float(os.getenv("DRAFT_TOP_P", "0.95"))
    DRAFT_FREQUENCY_PENALTY: float = float(os.getenv("DRAFT_FREQUENCY_PENALTY", "0.1"))

    # Model parameters — reviews & edits (precise, conservative)
    REVIEW_TEMPERATURE: float = float(os.getenv("REVIEW_TEMPERATURE", "0.3"))
    REVIEW_MAX_TOKENS: int = int(os.getenv("REVIEW_MAX_TOKENS", "1024"))

    # Model parameters — outline suggestions (structured)
    SUGGEST_TEMPERATURE: float = float(os.getenv("SUGGEST_TEMPERATURE", "0.7"))
    SUGGEST_MAX_TOKENS: int = int(os.getenv("SUGGEST_MAX_TOKENS", "4096"))

    # MySQL
    MYSQL_HOST: str = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT: int = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER: str = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD: str = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE: str = os.getenv("MYSQL_DATABASE", "novel_harness")

    @property
    def database_url(self) -> str:
        return (
            f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
            "?charset=utf8mb4"
        )


settings = Settings()
