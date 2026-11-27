# How I built this project with AI — my notes

I am new to Python and FastAPI, so I used AI as a coding partner while doing
this assignment. This note explains what I asked it, why I asked it, and which
decisions I kept for myself.

## Why I used AI

The assignment has four parts that are hard for a beginner:

1. a custom HMAC signing scheme (raw bytes, canonical string, `compare_digest`),
2. replay / timestamp protection and key rotation,
3. SQLite with concurrency and idempotency, and
4. async routes plus a pytest suite.

I knew *what* those things meant, but I did not know how to wire them together
in FastAPI. Instead of guessing for hours I asked AI for a **basic version
first**, then asked it to explain every file back to me. I treated the output as
a draft I had to review, not as a final answer.

## How I used it, step by step

| Step | What I asked AI | Why |
| --- | --- | --- |
| 1 | "Give me a simple folder structure and a working POST route." | I needed a skeleton I could run straight away. |
| 2 | "Show the signing rule and explain every line." | Security was the part I was most scared of getting wrong. |
| 3 | "Add replay protection with a nonce store and an old key." | A working example is easier to learn from than a blank page. |
| 4 | "Add Pydantic validation and SQLite with a UNIQUE key." | I wanted to see how validation and dedup fit together. |
| 5 | "Write tests for auth, ingestion and queries." | Tests tell me whether I actually understood the code. |
| 6 | "Break it, run pytest, and fix it with me." | I pasted the real errors back and asked for the *reason*, not just the fix. |
| 7 | "Make it simpler — I'm a beginner." | I removed clever bits so I can explain every line in the review. |
| 8 | "Write the README, .env example, client script and Bruno examples." | I needed a demo that does not require hand-crafting signed headers. |

I did not accept code I could not explain. When AI used something I did not
know — for example `@model_validator(mode="before")`, `asyncio.to_thread`, or
WAL mode — I asked "why is this here?" before moving on.

## Decisions we made together (and why)

| Decision | Reason |
| --- | --- |
| SQLite with WAL instead of PostgreSQL | No database server to install, but still safe concurrent reads. |
| In-memory nonce store instead of Redis | Tests run with zero external services. I documented that a restart forgets old nonces. |
| One active secret + one old secret | Enough to show rotation during a grace window without a key database. |
| Verify the signature **before** `json.loads` | That is the whole point of the auth boundary: no business logic runs on unverified bytes. |
| Check the timestamp before the nonce | A stale request should fail as stale, not be reported as a replay. |
| `UNIQUE (flight_id, sequence)` | Idempotency comes from the database, so two concurrent retries cannot double-insert. |
| State = highest sequence | Late packets stay in history but cannot move the state backwards. |
| Plain `for` loop when trying the secrets | I read an explicit loop faster than a clever one-liner. |
| Helpers repeated in each test file | Fixtures / `conftest.py` felt like magic at first; a little duplication is fine in a small project. |
| 1–500 records and a 1 MB body cap | Simple backpressure without a queue. |
| Explicit SQL text instead of built-up column strings | Easier for me to read, and no string interpolation in SQL. |

## What I checked myself

* Ran `pytest -q` after every change and read the failures.
* Sent real requests with `python client_signer.py` against a locally running server.
* Confirmed a tampered body and a reused nonce are rejected (401 / 409).
* Checked that no secret is logged — only request id, method, path and status code.
* Re-read every file and removed anything I could not explain in one sentence.

## What I learned from this

* FastAPI dependencies (`Depends(verify_request)`) keep auth out of the route handlers.
* `hmac.compare_digest` matters because normal `==` leaks timing information.
* `recorded_at` (from the aircraft) and `ingested_at` (from the server) are two
  different clocks; mixing them causes subtle bugs.
* `asyncio.to_thread` stops blocking SQLite calls from freezing the event loop.
* A unique constraint is simpler and safer than a manual "have I seen this?"
  check in application code.
