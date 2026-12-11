from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings, read from the environment or a .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="RA_", extra="ignore")

    chat_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    docs_dir: str = "docs"
    chroma_dir: str = "data/chroma_db"
    web_results_per_query: int = 5
    local_results_per_query: int = 4
    max_sub_questions: int = 5
    max_review_rounds: int = 2
    ask_clarifying_questions: bool = True


settings = Settings()
