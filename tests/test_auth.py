import json
import time
import uuid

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


def test_valid_signature_is_accepted(client):
    response = send(client, [make_record()])
    assert response.status_code == 201


def test_wrong_secret_is_rejected(client):
    response = send(client, [make_record()], secret="wrong-secret")
    assert response.status_code == 401


def test_tampered_body_is_rejected(client):
    original = json.dumps({"records": [make_record()]}).encode()
    changed = json.dumps({"records": [make_record(altitude_ft=999)]}).encode()
    headers = sign_headers(original)

    response = client.post(URL, content=changed, headers=headers)

    assert response.status_code == 401


def test_tampered_query_is_rejected(client):
    body = json.dumps({"records": [make_record()]}).encode()
    headers = sign_headers(body)

    response = client.post(URL + "?source=test", content=body, headers=headers)

    assert response.status_code == 401


def test_old_timestamp_is_rejected(client):
    old = str(int(time.time()) - 300)
    response = send(client, [make_record()], timestamp=old)
    assert response.status_code == 401


def test_future_timestamp_is_rejected(client):
    future = str(int(time.time()) + 300)
    response = send(client, [make_record()], timestamp=future)
    assert response.status_code == 401


def test_replayed_nonce_is_rejected(client):
    nonce = str(uuid.uuid4())
    first = send(client, [make_record(sequence=1)], nonce=nonce)
    second = send(client, [make_record(sequence=2)], nonce=nonce)

    assert first.status_code == 201
    assert second.status_code == 409


def test_old_key_is_accepted(client):
    response = send(client, [make_record()], secret="old-secret-a")
    assert response.status_code == 201


def test_revoked_client_is_rejected(client):
    response = send(
        client,
        [make_record()],
        client_id="client-revoked",
        secret="revoked-secret",
    )
    assert response.status_code == 401


def test_missing_headers_are_rejected(client):
    body = json.dumps({"records": [make_record()]}).encode()
    response = client.post(URL, content=body)
    assert response.status_code == 401
