# Flight Telemetry Gateway (basic version)

A small FastAPI service. Aircraft send signed telemetry, the service checks the
signature, saves the readings in SQLite, and answers questions about flights.

## Run it

Use Python 3.11 or newer. Install the packages once:

```bash
pip install -r requirements.txt
```

Start the server:

```bash
uvicorn app.main:app --reload
```

Send one example reading from another terminal:

```bash
python client_signer.py
```

Run the tests:

```bash
pytest -q
```

To test in Bruno, open `bruno/` as a collection and turn on Developer Mode for
that collection. The folder script in `bruno/01-Telemetry/folder.bru` creates the
four signed headers for you, so you only press Send. Run the folders in order:
`01-Telemetry` first, then `02-Flights`. From a terminal you can also run:

```bash
cd bruno
npx @usebruno/cli run . -r --sandbox=developer
```

Copy `.env.example` to `.env` if you want to change the settings.

## The folders

| File | Meaning |
| --- | --- |
| `app/main.py` | Creates the app, stores settings, adds a request id |
| `app/config.py` | Settings read from environment variables |
| `app/auth/signing.py` | Builds the string to sign and checks the HMAC |
| `app/auth/nonce.py` | Remembers nonces so they cannot be reused |
| `app/auth/verify.py` | Checks headers before any route runs |
| `app/models/telemetry.py` | Validates one reading and a batch of readings |
| `app/db/store.py` | SQLite insert and select statements |
| `app/routes/telemetry.py` | `POST /api/v1/telemetry` |
| `app/routes/flights.py` | `GET` state and history |
| `client_signer.py` | Pretends to be the aircraft client |
| `bruno/` | Bruno collection with signed POST examples |

## Signing

The client sends four headers:

```
X-Client-Key-Id: client-a
X-Timestamp: 1795780248
X-Nonce: d827d8f7b03e3672117789aaf9aaf2de
X-Signature: 547851bf...
```

The string that is signed has five lines:

```
POST
/api/v1/telemetry
1795780248
d827d8f7b03e3672117789aaf9aaf2de
sha256_hex_of_the_raw_body
```

`client_signer.py` shows how to build it. The server reads the raw body first,
then checks the signature, and only then parses JSON. A timestamp older than
30 seconds is rejected. A nonce can be used only once for 120 seconds.

The starter clients are:

| Client | Secret |
| --- | --- |
| `client-a` | `primary-secret-a` |
| `client-a` (old key) | `old-secret-a` |
| `client-revoked` | rejected |

## Endpoints

| Request | Result |
| --- | --- |
| `POST /api/v1/telemetry` | `201` with `received`, `inserted`, `duplicates` |
| `GET /api/v1/flights/{flight_id}/state` | Latest reading, or `404` |
| `GET /api/v1/flights/{flight_id}/telemetry` | History, `from`, `to`, `limit`, `offset` |


## Rules used in the code

* A batch has 1 to 500 readings. Bad values give `422`.
* `(flight_id, sequence)` is unique. A retry inserts nothing and reports it as
  a duplicate, so the same packet never counts twice.
* Old packets are still stored in history. The state endpoint picks the highest
  sequence, so a late packet cannot move the state backwards.
* `recorded_at` comes from the aircraft, `ingested_at` is added by the server.
* `stale` is `true` when the newest `recorded_at` is older than 60 seconds.
* SQLite uses WAL mode, and database work runs in a thread so the server stays
  responsive. The nonce store is in memory, so a restart forgets old nonces.

## Tests

* `tests/test_auth.py` — signatures, timestamps, nonces, key rotation.
* `tests/test_telemetry.py` — batches, validation, duplicates.
* `tests/test_flights.py` — state, stale flights, history.
