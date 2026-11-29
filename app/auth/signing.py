import hashlib
import hmac
from datetime import datetime, timezone

# from string to timestamp datetime
def parse_timestamp(value: str) -> datetime:
    text = value.strip()

    try:
        number = float(text)
    except ValueError:
        number = None

    if number is not None:
        if abs(number) > 10_000_000_000: #anything above it is definitely ms.
            number = number / 1000 #change to seconds
        return datetime.fromtimestamp(number, tz=timezone.utc)

    if text.endswith("Z"):
        text = text[:-1] + "+00:00"

    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        raise ValueError("timestamp needs a timezone")
    return parsed.astimezone(timezone.utc)

# headers + body to canonical string
def build_canonical_string(
    method: str,
    path: str,
    query: str,
    timestamp: str,
    nonce: str,
    body: bytes,
) -> str:
    body_hash = hashlib.sha256(body).hexdigest()
    target = path + "?" + query if query else path
    return "\n".join([method.upper(), target, timestamp, nonce, body_hash])


def signature_is_valid(secret: str, canonical: str, signature: str) -> bool:
    if not signature:
        return False
    expected = hmac.new(
        secret.encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
