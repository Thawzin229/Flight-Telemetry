import json

import pytest
from fastapi.testclient import TestClient

from app.auth.nonce import NonceStore
from app.config import Settings
from app.db.store import Store
from app.main import app
from client_signer import make_record, sign_headers

URL = "/api/v1/telemetry"


def make_client(tmp_path):
    settings = Settings(database_path=str(tmp_path / "test.db"))
    app.state.settings = settings
    app.state.nonces = NonceStore(settings.nonce_ttl_seconds)
    app.state.store = Store(settings.database_path)
    return TestClient(app)


def send(client, records=None, *, body=None, **sign_options):
    if body is None:
        body = {"records": records}
    if not isinstance(body, bytes):
        body = json.dumps(body, separators=(",", ":")).encode()
    headers = sign_headers(body, **sign_options)
    return client.post(URL, content=body, headers=headers)


@pytest.fixture
def client(tmp_path):
    return make_client(tmp_path)


def test_batch_is_saved(client):
    records = [make_record(sequence=1), make_record(sequence=2)]
    response = send(client, records)

    assert response.status_code == 201
    assert response.json() == {"received": 2, "inserted": 2, "duplicates": 0}


def test_single_record_without_wrapper_is_saved(client):
    response = send(client, body=make_record())
    assert response.status_code == 201
    assert response.json()["received"] == 1


def test_same_batch_twice_is_idempotent(client):
    records = [make_record(sequence=1), make_record(sequence=2)]

    send(client, records)
    retry = send(client, records)

    assert retry.status_code == 201
    assert retry.json() == {"received": 2, "inserted": 0, "duplicates": 2}


def test_latitude_out_of_bounds_returns_422(client):
    response = send(client, [make_record(latitude=91)])
    assert response.status_code == 422


def test_negative_speed_returns_422(client):
    response = send(client, [make_record(ground_speed_kts=-1)])
    assert response.status_code == 422


def test_empty_batch_returns_422(client):
    response = send(client, [])
    assert response.status_code == 422


def test_batch_over_500_returns_422(client):
    records = [make_record(sequence=number) for number in range(501)]
    response = send(client, records)
    assert response.status_code == 422


def test_extra_field_returns_422(client):
    response = send(client, [make_record(extra_field="oops")])
    assert response.status_code == 422


def test_large_body_returns_413(client):
    app.state.settings.max_body_bytes = 100
    response = send(client, [make_record()])
    assert response.status_code == 413
