# NOTES.md — How I Built This

I'm early in my Python journey. I used AI for some parts of this project
(not all of it).

---

## 1. What I Used AI For

- **Database connection setup** (`app/db/store.py`) — AI helped with the
  SQLite connection and SQL helpers. I read every line and understand it
  (section 3).
- **Bruno collection** (`bruno/`) — AI helped generate the collection and
  the signing script. I ran it and checked it works (section 4).
- **Signing logic** (`app/auth/signing.py`) — AI helped with the HMAC and
  canonical string. I reviewed it and fixed a bug (section 2).
- **Python Methods** — I use agentic coding to write me an example of add_telemery
  and some python funtions and methods that i dont know about then i explored every single line 
  of code and i tried to write myself and understand it.


## 2. Key Python Patterns I Learned

**`asyncio.to_thread`** — Runs a sync function (like SQLite) in a worker
thread, so it doesn't block the async event loop. SQLite is synchronous;
calling it directly in an async handler would freeze the server.

**`Depends(verify_request)`** — FastAPI runs `verify_request(request)`
before the handler. If it raises 401/409/413, the handler never runs.
If it returns `"client-a"`, that value is injected as `client_id`.

**`hmac.compare_digest`** — Constant-time comparison, used instead of
`==` to prevent timing attacks.

**`threading.Lock`** (in `nonce.py`) — Makes the nonce check-and-insert
atomic, so two concurrent requests with the same nonce can't both be
accepted.

**`time.monotonic()`** — Used for TTL expiry in the nonce store. Never
goes backwards, so it's safe for measuring durations.

---

## 3. Bruno Collection (Manual Testing)

`bruno/` is a collection I use to test the API by hand. A folder script
signs each request automatically — you just click Send.

To run:
```bash
cd bruno
npx @usebruno/cli run . -r --sandbox=developer