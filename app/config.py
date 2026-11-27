from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_path: str = "telemetry.db"
    max_body_bytes: int = 1_000_000
    timestamp_skew_seconds: int = 30
    nonce_ttl_seconds: int = 120
    stale_after_seconds: int = 60

    client_id: str = "client-a"
    client_secret: str = "primary-secret-a"
    old_client_secret: str = "old-secret-a"
    revoked_client_id: str = "client-revoked"
    revoked_client_secret: str = "revoked-secret"
