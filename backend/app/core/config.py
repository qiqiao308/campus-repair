"""应用配置。

所有可变配置来自环境变量或 backend/.env（模板见 .env.example），
密钥使用 SecretStr 包装，打印配置时不会泄露明文。
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import quote_plus

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

#: backend/ 目录，与启动时的工作目录无关
BACKEND_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_SECRET_KEY = "change-me-to-a-random-string-at-least-32-chars"

Environment = Literal["dev", "test", "prod"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---------- 应用 ----------
    app_name: str = "校园设施报修系统"
    app_version: str = "1.0.0"
    environment: Environment = "dev"
    debug: bool = False
    api_prefix: str = "/api/v1"
    secret_key: SecretStr = SecretStr(DEFAULT_SECRET_KEY)
    access_token_expire_minutes: int = Field(30, ge=5, le=24 * 60)
    refresh_token_expire_days: int = Field(7, ge=1, le=30)
    log_level: str = "INFO"
    cors_origins: str = (
        "http://localhost:5173,http://localhost:5174,"
        "http://127.0.0.1:5173,http://127.0.0.1:5174"
    )

    # ---------- MySQL ----------
    db_host: str = "127.0.0.1"
    db_port: int = Field(3306, ge=1, le=65535)
    db_user: str = "root"
    db_password: SecretStr = SecretStr("")
    db_name: str = "campus_repair"
    test_db_name: str = "campus_repair_test"

    # ---------- Redis ----------
    redis_host: str = "127.0.0.1"
    redis_port: int = Field(6379, ge=1, le=65535)
    redis_password: SecretStr = SecretStr("")
    redis_db: int = 0
    redis_test_db: int = 15
    cache_ttl_facility: int = Field(120, ge=1)
    cache_ttl_stats: int = Field(60, ge=1)
    agent_session_ttl_seconds: int = Field(1800, ge=60)

    # ---------- 大模型 ----------
    llm_provider: str = "deepseek"
    llm_base_url: str = "https://api.deepseek.com"
    llm_model: str = "deepseek-chat"
    llm_api_key: SecretStr = SecretStr("")
    llm_timeout_seconds: float = Field(25.0, gt=0)
    llm_max_tokens: int = Field(800, ge=1)
    llm_temperature: float = Field(0.2, ge=0, le=2)

    # ---------- 上传 ----------
    upload_dir: str = "uploads"
    max_upload_size_mb: int = Field(5, ge=1, le=20)

    # ---------- 初始化 ----------
    auto_seed: bool = False
    seed_default_password: SecretStr = SecretStr("123456")

    # ---------- 派生属性 ----------
    @property
    def is_production(self) -> bool:
        return self.environment == "prod"

    @property
    def database_url(self) -> str:
        return self.mysql_url(self.db_name)

    @property
    def test_database_url(self) -> str:
        return self.mysql_url(self.test_db_name)

    @property
    def server_url(self) -> str:
        """不带库名的连接串，用于建库。"""
        return self.mysql_url("")

    @property
    def redis_url(self) -> str:
        password = self.redis_password.get_secret_value()
        auth = f":{quote_plus(password)}@" if password else ""
        return f"redis://{auth}{self.redis_host}:{self.redis_port}/{self.redis_db}"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        path = Path(self.upload_dir)
        if not path.is_absolute():
            path = BACKEND_ROOT / path
        return path

    def mysql_url(self, db_name: str) -> str:
        user = quote_plus(self.db_user)
        password = quote_plus(self.db_password.get_secret_value())
        return (
            f"mysql+pymysql://{user}:{password}@{self.db_host}:{self.db_port}/{db_name}"
            "?charset=utf8mb4"
        )

    @model_validator(mode="after")
    def _check_security(self) -> "Settings":
        if self.is_production:
            key = self.secret_key.get_secret_value()
            if len(key) < 32 or key == DEFAULT_SECRET_KEY:
                raise ValueError("生产环境必须配置至少 32 位的随机 SECRET_KEY")
            if "*" in self.cors_origins:
                raise ValueError("生产环境不允许 CORS_ORIGINS 使用通配符")
        if not self.llm_api_key.get_secret_value():
            import os

            self.llm_api_key = SecretStr(os.environ.get("DEEPSEEK_API_KEY", ""))
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


def describe_settings() -> dict[str, str]:
    """可安全写日志的配置摘要。"""
    s = get_settings()
    return {
        "env": s.environment,
        "database": f"{s.db_host}:{s.db_port}/{s.db_name}",
        "redis": f"{s.redis_host}:{s.redis_port}/{s.redis_db}",
        "llm_provider": s.llm_provider if s.llm_api_key.get_secret_value() else "rules",
        "version": s.app_version,
    }
