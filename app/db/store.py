import sqlite3
from datetime import datetime, timezone

from app.models.telemetry import Record


class Store:
    def __init__(self, path: str):
        self.path = path
        with self.connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS telemetry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    flight_id TEXT NOT NULL,
                    aircraft_id TEXT NOT NULL,
                    sequence INTEGER NOT NULL,
                    recorded_at TEXT NOT NULL,
                    latitude REAL NOT NULL,
                    longitude REAL NOT NULL,
                    altitude_ft REAL NOT NULL,
                    ground_speed_kts REAL NOT NULL,
                    heading_deg REAL NOT NULL,
                    vertical_rate_fpm REAL NOT NULL,
                    engine_temp_c REAL,
                    fuel_remaining_kg REAL,
                    status_flags INTEGER,
                    ingested_at TEXT NOT NULL,
                    UNIQUE (flight_id, sequence)
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS telemetry_flight_time "
                "ON telemetry (flight_id, recorded_at)"
            )

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA busy_timeout=5000")
        return connection

    def add_all(self, records: list[Record]) -> tuple[int, int]:
        added = 0
        ingested_at = datetime.now(timezone.utc).isoformat()

        with self.connect() as connection:
            for record in records:
                values = (
                    record.flight_id,
                    record.aircraft_id,
                    record.sequence,
                    record.recorded_at.isoformat(),
                    record.latitude,
                    record.longitude,
                    record.altitude_ft,
                    record.ground_speed_kts,
                    record.heading_deg,
                    record.vertical_rate_fpm,
                    record.engine_temp_c,
                    record.fuel_remaining_kg,
                    record.status_flags,
                    ingested_at,
                )
                result = connection.execute(
                    """
                    INSERT OR IGNORE INTO telemetry (
                        flight_id, aircraft_id, sequence, recorded_at,
                        latitude, longitude, altitude_ft, ground_speed_kts,
                        heading_deg, vertical_rate_fpm, engine_temp_c,
                        fuel_remaining_kg, status_flags, ingested_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    values,
                )
                if result.rowcount == 1:
                    added += 1

        return added, len(records) - added

    def latest(self, flight_id: str) -> dict | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT * FROM telemetry WHERE flight_id = ? "
                "ORDER BY sequence DESC, recorded_at DESC LIMIT 1",
                (flight_id,),
            ).fetchone()
        return dict(row) if row else None

    def history(
        self,
        flight_id: str,
        start: str | None,
        end: str | None,
        limit: int,
        offset: int,
    ) -> list[dict]:
        sql = "SELECT * FROM telemetry WHERE flight_id = ?"
        values: list[object] = [flight_id]

        if start:
            sql += " AND recorded_at >= ?"
            values.append(start)
        if end:
            sql += " AND recorded_at <= ?"
            values.append(end)

        sql += " ORDER BY recorded_at ASC, sequence ASC LIMIT ? OFFSET ?"
        values.append(limit)
        values.append(offset)

        with self.connect() as connection:
            rows = connection.execute(sql, values).fetchall()
        return [dict(row) for row in rows]
