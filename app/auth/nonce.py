import threading
import time


class NonceStore:
    def __init__(self, ttl_seconds: int):
        self.ttl_seconds = ttl_seconds
        self.seen = {}
        self.lock = threading.Lock()

    def check_and_add(self, client_id: str, nonce: str) -> bool:
        now = time.monotonic()

        with self.lock:
            for key, expiry in list(self.seen.items()):
                if expiry < now:
                    del self.seen[key]

            key = (client_id, nonce)
            if key in self.seen:
                return False

            self.seen[key] = now + self.ttl_seconds
            return True
