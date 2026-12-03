import time


class SimpleCache:
    def __init__(self):
        self.items = {}

    def get(self, key):
        item = self.items.get(key)
        if item is None:
            return None
        value, expires_at = item
        if time.time() >= expires_at:
            del self.items[key]
            return None
        return value

    def set(self, key, value, ttl=90):
        self.items[key] = (value, time.time() + ttl)

    def invalidate(self):
        self.items.clear()
