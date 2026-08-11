import logging
import warnings

from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

# HS256 建议至少 32 字节；默认值仅供本地开发，生产务必覆盖。
_DEFAULT_SECRET_KEY = "dev-only-change-me-use-secrets-token-urlsafe-48"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )
    secret_key: str = _DEFAULT_SECRET_KEY
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    database_url: str = "sqlite:///./kb.db"
    upload_dir: str = "uploads"
    max_upload_size_mb: int = 20
    allowed_extensions: str = ".pdf,.md,.txt"
    chunk_size: int = 500
    chunk_overlap: int = 80
    embedding_base_url: str = "https://api.siliconflow.cn/v1"
    embedding_api_key: str = ""
    embedding_model: str = "BAAI/bge-m3"
    embedding_batch_size: int = 32
    embedding_timeout_seconds: float = 30.0
    search_top_k: int = 5
    search_min_score: float = 0.3
    chat_base_url: str = "https://api.siliconflow.cn/v1"
    chat_api_key: str = ""
    chat_model: str = "Qwen/Qwen2.5-7B-Instruct"
    chat_timeout_seconds: float = 60.0
    chat_temperature: float = 0.2
    chat_max_context_chars: int = 4000

    @property
    def allowed_extension_set(self) -> set[str]:
        return {item.strip().lower() for item in self.allowed_extensions.split(",")}

    def warn_if_insecure(self) -> None:
        if self.secret_key == _DEFAULT_SECRET_KEY or len(self.secret_key.encode()) < 32:
            message = (
                "SECRET_KEY 过短或仍为默认值。请在 .env 中设置至少 32 字节的随机密钥："
                'uv run python -c "import secrets; print(secrets.token_urlsafe(48))"'
            )
            warnings.warn(message, UserWarning, stacklevel=2)
            logger.warning(message)


settings = Settings()
settings.warn_if_insecure()
