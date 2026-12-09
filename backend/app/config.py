import os


class Settings:
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://linguachat:linguachat@db:5432/linguachat",
    )
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY", "linguachat-dev-secret-change-me")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
    ADMIN_USERNAME: str = os.getenv("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "admin123")
    SEED_DEMO: bool = os.getenv("SEED_DEMO", "1") == "1"

    # AI серіктес (мәтіндік ми): Anthropic Claude
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")

    # Міндетті емес: сапалы дауыс үшін OpenAI TTS. Кілт жоқ болса браузердің дауысы қолданылады
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    TTS_MODEL: str = os.getenv("TTS_MODEL", "gpt-4o-mini-tts")
    TTS_VOICE: str = os.getenv("TTS_VOICE", "nova")


settings = Settings()
