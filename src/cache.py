
import time
import logging

logger = logging.getLogger(__name__)


class SimpleCache:
    def __init__(self):
        self.items = {}

    def get(self, key):
        item = self.items.get(key)

        if item is None:
            logger.info("Cache MISS: %s", key)
            return None

        value, expires_at = item

        if time.time() >= expires_at:
            del self.items[key]
            logger.info("Cache EXPIRED: %s", key)
            return None

        logger.info("Cache HIT: %s", key)
        return value

    def set(self, key, value, ttl=90):
        self.items[key] = (value, time.time() + ttl)
        logger.info("Cache SET: %s (TTL: %s seconds)", key, ttl)

    def invalidate(self):
        self.items.clear()
        logger.info("Cache INVALIDATED: all entries cleared")
