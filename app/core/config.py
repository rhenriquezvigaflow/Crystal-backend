from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_LOCAL_ORIGINS = [
    "http://127.0.0.1",
    "http://localhost",
    "https://127.0.0.1",
    "https://localhost",
    "http://localhost:3000",
    "http://localhost:5173",
    "http://localhost:5174",
    "http://localhost:8085",
    "https://localhost:5173",
    "https://localhost:5174",
]

_WEAK_JWT_SECRETS = {
    "",
    "changeme",
    "change-me",
    "change-this-in-prod-please",
    "replace-me",
    "secret",
}
_WEAK_COLLECTOR_KEYS = {
    "",
    "changeme",
    "change-me",
    "crystal-secret-123",
    "replace-me",
}


def _parse_csv_list(value: Any) -> list[str]:
    if value is None:
        return []

    raw_items: list[Any]
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return []
        raw_items = raw.split(",")
    elif isinstance(value, list):
        raw_items = value
    else:
        raw_items = [value]

    normalized: list[str] = []
    seen: set[str] = set()
    for item in raw_items:
        if not isinstance(item, str):
            continue
        candidate = item.strip().rstrip("/")
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        normalized.append(candidate)
    return normalized


class Settings(BaseSettings):
    APP_ENV: str = Field(
        default="development",
        description="Application runtime environment",
    )
    DATABASE_URL: str
    DB_STATEMENT_TIMEOUT_MS: int = Field(
        default=120000,
        description="PostgreSQL statement timeout in milliseconds",
    )
    DB_LOCK_TIMEOUT_MS: int = Field(
        default=5000,
        description="PostgreSQL lock timeout in milliseconds",
    )
    DB_IDLE_TX_TIMEOUT_MS: int = Field(
        default=120000,
        description="PostgreSQL idle in transaction timeout in milliseconds",
    )
    DB_CONNECT_TIMEOUT_SEC: int = Field(
        default=10,
        description="Database connection timeout in seconds",
    )
    DB_POOL_TIMEOUT_SEC: int = Field(
        default=5,
        gt=0,
        description="SQLAlchemy pool checkout timeout in seconds",
    )
    DB_POOL_RECYCLE_SEC: int = Field(
        default=1800,
        description="SQLAlchemy pool recycle interval in seconds",
    )
    LOG_LEVEL: str = "INFO"
    AUTH_EVENT_LOG_FILE_PATH: str = "logs/eventos_autenticacion.jsonl"
    AUTH_EVENT_LOG_BACKUP_COUNT: int = Field(default=31, ge=0)
    PROXY_HEADERS_ENABLED: bool = Field(
        default=True,
        description="Honor X-Forwarded-* headers from trusted reverse proxies",
    )
    PROXY_TRUSTED_HOSTS: str = Field(
        default="127.0.0.1,::1,localhost",
        description="Trusted reverse proxy hosts",
    )
    CORS_ALLOWED_ORIGINS: str = Field(
        default=",".join(DEFAULT_LOCAL_ORIGINS),
        description="Allowed browser origins for REST requests",
    )
    WS_ALLOWED_ORIGINS: str = Field(
        default="",
        description="Allowed browser origins for WebSocket connections",
    )
    WS_ALLOW_QUERY_TOKEN: bool = Field(
        default=False,
        description="Allow legacy WebSocket auth token in query string",
    )
    WS_HEARTBEAT_SEC: float = Field(
        default=15,
        description="WebSocket keepalive ping interval in seconds",
    )
    WS_MIN_HEARTBEAT_SEC: float = Field(
        default=1,
        description="Minimum allowed WebSocket heartbeat interval in seconds",
    )
    WS_SEND_TIMEOUT_SEC: float = Field(
        default=2,
        description="WebSocket send timeout in seconds",
    )
    WS_MIN_SEND_TIMEOUT_SEC: float = Field(
        default=0.1,
        description="Minimum allowed WebSocket send timeout in seconds",
    )
    COLLECTOR_API_KEY: str = Field(
        ...,
        description="API Key used by PLC collectors to ingest data"
    )
    JWT_SECRET_KEY: str = Field(
        ...,
        description="Secret key used to sign JWT tokens",
    )
    JWT_ALGORITHM: str = Field(
        default="HS256",
        description="JWT signing algorithm",
    )
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=1440,
        description="Access token expiration in minutes",
    )
    JWT_ISSUER: str = Field(
        default="crystal-scada",
        description="JWT issuer claim",
    )
    JWT_AUDIENCE: str | None = Field(
        default=None,
        description="Optional JWT audience claim",
    )
    SECURITY_ENFORCE_STRONG_SECRETS: bool = Field(
        default=False,
        description="Fail startup when weak shared secrets are configured",
    )
    INGEST_REQUEST_TIMEOUT_SEC: float = Field(
        default=12,
        gt=0,
        description="Ingest request timeout in seconds",
    )
    INGEST_DB_STATEMENT_TIMEOUT_MS: int = Field(
        default=8000,
        gt=0,
        description="PostgreSQL statement timeout applied only to ingest transactions",
    )
    INGEST_DB_LOCK_TIMEOUT_MS: int = Field(
        default=1500,
        gt=0,
        description="PostgreSQL lock timeout applied only to ingest transactions",
    )
    INGEST_COLLECTOR_SYNC_INTERVAL_SEC: float = Field(
        default=30,
        ge=0,
        description="Minimum interval between collector metadata syncs per lagoon",
    )
    BACKFILL_STORAGE_PATH: Path = Field(
        default=Path("D:/CrystalBackfill"),
        description="Storage root for resumable CSV.gz backfill transfers",
    )
    BACKFILL_MAX_ROWS: int = Field(default=20000, gt=0)
    BACKFILL_MAX_PART_SIZE_MB: int = Field(default=2, gt=0)
    BACKFILL_MAX_PARTS: int = Field(default=1000, gt=0)
    BACKFILL_MAX_FILE_SIZE_MB: int = Field(default=2048, gt=0)
    BACKFILL_STREAM_BLOCK_BYTES: int = Field(default=64 * 1024, ge=4096)
    BACKFILL_IMPORT_STATEMENT_TIMEOUT_MS: int = Field(
        default=600000,
        gt=0,
    )
    INGEST_RUNTIME_RESET_LOCK_TIMEOUT_SEC: float = Field(
        default=1,
        description="Timeout used to acquire the ingest runtime reset lock in seconds",
    )
    SCADA_RUNTIME_PLC_OFFLINE_TIMEOUT_SEC: int = Field(
        default=10,
        description="Seconds without realtime data before PLC status becomes offline",
    )
    SCADA_REALTIME_MAX_PAYLOAD_AGE_SEC: int = Field(
        default=10,
        description="Maximum payload age accepted for realtime WebSocket state updates",
    )
    SCADA_WATCHDOG_ENABLED: bool = Field(
        default=True,
        description="Enable watchdog recovery for stalled SCADA data",
    )
    SCADA_WATCHDOG_CHECK_INTERVAL_SEC: float = Field(
        default=20,
        description="Watchdog polling interval in seconds",
    )
    SCADA_WATCHDOG_TIMEOUT_SEC: float = Field(
        default=120,
        description="Stall timeout in seconds",
    )
    SCADA_WATCHDOG_STARTUP_GRACE_SEC: float = Field(
        default=60,
        description="Startup grace period before checks begin",
    )
    SCADA_WATCHDOG_RECOVERY_COOLDOWN_SEC: float = Field(
        default=90,
        description="Minimum seconds between recoveries",
    )
    SCADA_WATCHDOG_IDLE_TX_MAX_AGE_SEC: float = Field(
        default=60,
        description="Minimum age in seconds before idle in transaction sessions are terminated",
    )
    SCADA_WATCHDOG_HARD_RESTART: bool = Field(
        default=False,
        description="Terminate process on stall after recovery",
    )
    ALARM_TAG_COMM_LOSS_TIMEOUT_SEC: float = Field(
        default=60,
        description="Default comm loss timeout for tag-level alarms in seconds",
    )
    ALARM_LAGOON_COMM_LOSS_TIMEOUT_SEC: float = Field(
        default=21600,
        description="Default comm loss timeout for lagoon-level alarms in seconds",
    )
    ALARM_LAGOON_SIGNAL_MONITOR_ENABLED: bool = Field(
        default=True,
        description="Enable background monitor for lagoon no-signal alarms",
    )
    ALARM_LAGOON_SIGNAL_STARTUP_GRACE_SEC: float = Field(
        default=120,
        description="Startup grace period for lagoon no-signal monitor in seconds",
    )
    ALARM_LAGOON_SIGNAL_CHECK_INTERVAL_SEC: float = Field(
        default=30,
        description="Background monitor interval in seconds",
    )
    MAIL_USERNAME: str = Field(
        default="",
        description="SMTP username for notification emails",
    )
    MAIL_PASSWORD: str = Field(
        default="",
        description="SMTP password for notification emails",
    )
    MAIL_FROM: str = Field(
        default="",
        description="From email address for notification emails",
    )
    MAIL_PORT: int = Field(
        default=587,
        description="SMTP port for notification emails",
    )
    MAIL_SERVER: str = Field(
        default="smtp-mail.outlook.com",
        description="SMTP server hostname for notification emails",
    )
    MAIL_STARTTLS: bool = Field(
        default=True,
        description="Use STARTTLS for SMTP connections",
    )
    MAIL_SSL_TLS: bool = Field(
        default=False,
        description="Use SSL/TLS for SMTP connections",
    )
    MAIL_FROM_NAME: str = Field(
        default="Crystal SCADA",
        description="Optional sender display name for notification emails",
    )
    MAIL_TIMEOUT_SEC: int = Field(
        default=15,
        description="SMTP timeout for notification delivery in seconds",
    )
    MAIL_DISPATCH_MAX_WORKERS: int = Field(
        default=2,
        description="Maximum background workers used for notification delivery",
    )

    @model_validator(mode="after")
    def validate_ingest_timeout_order(self) -> "Settings":
        request_timeout_ms = self.INGEST_REQUEST_TIMEOUT_SEC * 1000
        pool_timeout_ms = self.DB_POOL_TIMEOUT_SEC * 1000

        if self.INGEST_DB_LOCK_TIMEOUT_MS >= self.INGEST_DB_STATEMENT_TIMEOUT_MS:
            raise ValueError(
                "INGEST_DB_LOCK_TIMEOUT_MS must be lower than "
                "INGEST_DB_STATEMENT_TIMEOUT_MS"
            )
        if self.INGEST_DB_STATEMENT_TIMEOUT_MS >= request_timeout_ms:
            raise ValueError(
                "INGEST_DB_STATEMENT_TIMEOUT_MS must be lower than "
                "INGEST_REQUEST_TIMEOUT_SEC"
            )
        if pool_timeout_ms >= request_timeout_ms:
            raise ValueError(
                "DB_POOL_TIMEOUT_SEC must be lower than "
                "INGEST_REQUEST_TIMEOUT_SEC"
            )
        return self

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.strip().lower() in {"prod", "production"}

    @property
    def proxy_trusted_hosts(self) -> list[str]:
        return _parse_csv_list(self.PROXY_TRUSTED_HOSTS)

    @property
    def cors_allowed_origins(self) -> list[str]:
        return _parse_csv_list(self.CORS_ALLOWED_ORIGINS)

    @property
    def ws_allowed_origins(self) -> list[str]:
        return _parse_csv_list(self.WS_ALLOWED_ORIGINS)

    @property
    def effective_ws_allowed_origins(self) -> list[str]:
        if self.ws_allowed_origins:
            return self.ws_allowed_origins
        return self.cors_allowed_origins

    @property
    def email_templates_dir(self) -> Path:
        return Path(__file__).resolve().parents[1] / "templates" / "email"

    @property
    def is_mail_configured(self) -> bool:
        return all(
            [
                self.MAIL_USERNAME.strip(),
                self.MAIL_PASSWORD.strip(),
                self.MAIL_FROM.strip(),
                self.MAIL_SERVER.strip(),
                self.MAIL_PORT > 0,
            ]
        )

    def _is_weak_jwt_secret(self) -> bool:
        secret = self.JWT_SECRET_KEY.strip()
        return secret.lower() in _WEAK_JWT_SECRETS or len(secret) < 32

    def _is_weak_collector_api_key(self) -> bool:
        api_key = self.COLLECTOR_API_KEY.strip()
        return api_key.lower() in _WEAK_COLLECTOR_KEYS or len(api_key) < 24

    def security_warnings(self) -> list[str]:
        warnings: list[str] = []
        if self._is_weak_jwt_secret():
            warnings.append(
                "JWT_SECRET_KEY is weak; rotate it to a random value with at least 32 characters."
            )
        if self._is_weak_collector_api_key():
            warnings.append(
                "COLLECTOR_API_KEY is weak; rotate it to a random value with at least 24 characters."
            )
        return warnings

    def validate_runtime_security(self) -> None:
        if not (self.SECURITY_ENFORCE_STRONG_SECRETS or self.is_production):
            return

        issues = self.security_warnings()
        if issues:
            raise ValueError(" ; ".join(issues))

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="forbid",
    )


settings = Settings()
