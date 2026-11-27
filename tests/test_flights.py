import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.auth.nonce import NonceStore
from app.config import Settings
from app.db.store import Store
from app.main import app
from client_signer import make_record, sign_headers

STATE = "/api/v1/flights/FL-100/state"
HISTORY = "/api/v1/flights/FL-100/telemetry"


def minutes_ago(minutes):
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()


def make_client(tmp_path):
    settings = Settings(database_path=str(tmp_path / "test.db"))
    app.state.settings = settings
    app.state.nonces = NonceStore(settings.nonce_ttl_seconds)
    app.state.store = Store(settings.database_path)
    return TestClient(app)


def send(client, records):
    body = json.dumps({"records": records}, separators=(",", ":")).encode()
    headers = sign_headers(body)
    return client.post("/api/v1/telemetry", content=body, headers=headers)


@pytest.fixture
def client(tmp_path):
    return make_client(tmp_path)


def test_state_returns_newest_record(client):
    records = [
        make_record(sequence=1, recorded_at=minutes_ago(2), altitude_ft=30_000),
        make_record(sequence=2, recorded_at=minutes_ago(0), altitude_ft=35_000),
    ]
    send(client, records)

    response = client.get(STATE)

    assert response.status_code == 200
    assert response.json()["sequence"] == 2
    assert response.json()["altitude_ft"] == 35_000
    assert response.json()["stale"] is False


def test_late_record_does_not_rewind_state(client):
    send(client, [make_record(sequence=5, recorded_at=minutes_ago(1), altitude_ft=35_000)])
    send(client, [make_record(sequence=4, recorded_at=minutes_ago(2), altitude_ft=10_000)])

    state = client.get(STATE).json()

    assert state["sequence"] == 5
    assert state["altitude_ft"] == 35_000
    assert client.get(HISTORY).json()["count"] == 2


def test_old_record_is_marked_stale(client):
    send(client, [make_record(recorded_at=minutes_ago(10))])
    state = client.get(STATE).json()
    assert state["stale"] is True


def test_unknown_flight_returns_404(client):
    response = client.get("/api/v1/flights/FL-999/state")
    assert response.status_code == 404


def test_history_filters_by_time_and_pagination(client):
    records = [
        make_record(sequence=1, recorded_at=minutes_ago(5)),
        make_record(sequence=2, recorded_at=minutes_ago(3)),
        make_record(sequence=3, recorded_at=minutes_ago(1)),
    ]
    send(client, records)

    filtered = client.get(HISTORY, params={"from": minutes_ago(4), "limit": 10}).json()
    assert [row["sequence"] for row in filtered["records"]] == [2, 3]

    page = client.get(
        HISTORY, params={"from": minutes_ago(6), "limit": 1, "offset": 1}
    ).json()
    assert page["count"] == 1
    assert page["records"][0]["sequence"] == 2
