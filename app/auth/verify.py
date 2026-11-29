from datetime import datetime, timezone

from fastapi import HTTPException, Request

from app.auth.signing import build_canonical_string, parse_timestamp, signature_is_valid

NEEDED_HEADERS = [
    "X-Client-Key-Id",
    "X-Timestamp",
    "X-Nonce",
    "X-Signature",
]


async def verify_request(request: Request) -> str:
    settings = request.app.state.settings
    nonces = request.app.state.nonces

    for name in NEEDED_HEADERS:
        if not request.headers.get(name):
            raise HTTPException(status_code=401, detail="Missing header: " + name)

    body = await request.body()
    if len(body) > settings.max_body_bytes:
        raise HTTPException(status_code=413, detail="Body is too large")

    client_id = request.headers["X-Client-Key-Id"]
    timestamp = request.headers["X-Timestamp"]
    nonce = request.headers["X-Nonce"]
    signature = request.headers["X-Signature"]

    try:
        sent_at = parse_timestamp(timestamp)
    except (ValueError, OverflowError):
        raise HTTPException(status_code=401, detail="Bad timestamp")

    age = abs((datetime.now(timezone.utc) - sent_at).total_seconds())
    if age > settings.timestamp_skew_seconds:
        raise HTTPException(status_code=401, detail="Timestamp is outside the window")

     # i use this to revoke a client, but we can use db data to check the client
    if client_id == settings.revoked_client_id:
        raise HTTPException(status_code=401, detail="Client is revoked")
    if client_id != settings.client_id:
        raise HTTPException(status_code=401, detail="Unknown client")

    canonical = build_canonical_string(
        request.method,
        request.url.path,
        request.url.query,
        timestamp,
        nonce,
        body,
    )

    secrets = [settings.client_secret] # key rotation
    if settings.old_client_secret:
        secrets.append(settings.old_client_secret)

    signature_ok = False
    for secret in secrets:
        if signature_is_valid(secret, canonical, signature):
            signature_ok = True
            break

    if not signature_ok:
        raise HTTPException(status_code=401, detail="Invalid signature")

    if not nonces.check_and_add(client_id, nonce):
        raise HTTPException(status_code=409, detail="Nonce already used")

    return client_id
