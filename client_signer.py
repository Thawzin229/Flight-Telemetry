import argparse
import hashlib
import hmac
import json
import time
import uuid
from datetime import datetime, timezone

import httpx

from app.auth.signing import build_canonical_string

PATH = "/api/v1/telemetry"


def sign_headers(
    body: bytes,
    client_id: str = "client-a",
    secret: str = "primary-secret-a",
    timestamp: str | None = None,
    nonce: str | None = None,
) -> dict[str, str]:
    timestamp = timestamp or str(int(time.time()))
    nonce = nonce or str(uuid.uuid4())
    canonical = build_canonical_string("POST", PATH, "", timestamp, nonce, body)
    signature = hmac.new(
        secret.encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return {
        "X-Client-Key-Id": client_id,
        "X-Timestamp": timestamp,
        "X-Nonce": nonce,
        "X-Signature": signature,
    }


def make_record(
    flight_id: str = "FL-100", sequence: int = 1, **changes: object
) -> dict:
    record = {
        "flight_id": flight_id,
        "aircraft_id": "AC-1",
        "sequence": sequence,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "latitude": 51.5,
        "longitude": -0.12,
        "altitude_ft": 35_000,
        "ground_speed_kts": 480,
        "heading_deg": 270,
        "vertical_rate_fpm": 0,
        "engine_temp_c": 620,
        "fuel_remaining_kg": 8_200,
        "status_flags": 0,
    }
    record.update(changes)
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description="Send one signed telemetry reading.")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--client-id", default="client-a")
    parser.add_argument("--secret", default="primary-secret-a")
    parser.add_argument("--flight-id", default="FL-100")
    args = parser.parse_args()

    body = json.dumps({"records": [make_record(flight_id=args.flight_id)]}).encode()
    headers = sign_headers(body, args.client_id, args.secret)
    response = httpx.post(args.url + PATH, content=body, headers=headers, timeout=10)
    print(response.status_code)
    print(response.text)


if __name__ == "__main__":
    main()
