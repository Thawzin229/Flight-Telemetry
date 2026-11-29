from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flight_id: str = Field(min_length=1, max_length=64)
    aircraft_id: str = Field(min_length=1, max_length=64)
    sequence: int = Field(ge=0)
    recorded_at: datetime
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    altitude_ft: float = Field(ge=-2_000, le=150_000)
    ground_speed_kts: float = Field(ge=0, le=2_000)
    heading_deg: float = Field(ge=0, le=360)
    vertical_rate_fpm: float = Field(ge=-20_000, le=20_000)
    engine_temp_c: float | None = None
    fuel_remaining_kg: float | None = None
    status_flags: int | None = None

    @field_validator("recorded_at")
    @classmethod
    def make_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class Batch(BaseModel):
    records: list[Record] = Field(min_length=1, max_length=500)

    @model_validator(mode="before")
    @classmethod
    def allow_one_record(cls, data: object) -> object:
        if isinstance(data, dict) and "records" not in data: #single record condition
            return {"records": [data]}
        return data
