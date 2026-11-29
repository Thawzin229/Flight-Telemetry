import threading
import time


class NonceStore:
    def __init__(self, ttl_seconds: int):
        self.ttl_seconds = ttl_seconds
        self.seen = {} # bucket to store the seen nonces with their expiry times
        self.lock = threading.Lock() # to prevent race conditions 

    def check_and_add(self, client_id: str, nonce: str) -> bool:
        now = time.monotonic()

        with self.lock:
            for key, expiry in list(self.seen.items()):
                if expiry < now:
                    del self.seen[key] #remove the expired nonce (tag)

            key = (client_id, nonce)
            if key in self.seen: ##still exist, so we dont need to add it again, its a duplicate
                return False

            self.seen[key] = now + self.ttl_seconds
            return True
