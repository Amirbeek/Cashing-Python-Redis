import redis
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

class Cache:
    def __init__(self, redis_url, redis_client=None, namespace="myapp"):
        if redis_client:
            self.r = redis_client
        else:
            self.r = redis.from_url(redis_url, decode_responses=True)
        self.ns = namespace

    def _key(self, key):
        return f"{self.ns}:item:{key}"

    def set_item(self, key, data_dict, ttl=None):
        redis_key = self._key(key)
        payload = json.dumps(data_dict)

        if ttl:
            self.r.set(redis_key, payload, ex=ttl) # TTL in seconds
        else:
            self.r.set(redis_key, payload)

        try:
            self.r.publish(f"{self.ns}:events", json.dumps({
                "type": "item_updated",
                "item_id": key,
                "version": data_dict.get("version"),
                "timestamp": datetime.utcnow().isoformat()
            }))
        except Exception as e:
            logger.exception("Failed to publish cache event: %s", e)

    def get_item(self, key):
        redis_key = self._key(key)
        raw_data = self.r.get(redis_key)

        if not raw_data:
            return None
        try:
            return json.loads(raw_data)
        except json.JSONDecodeError:
            logger.warning(f"Invalid JSON for key {redis_key}")
            return None

    def delete_item(self, key):
        redis_key = self._key(key)
        self.r.delete(redis_key)
        try:
            self.r.publish(f"{self.ns}:events", json.dumps({
                "type": "item_deleted",
                "item_id": key,
                "timestamp": datetime.utcnow().isoformat()
            }))
        except Exception as e:
            logger.exception("Failed to publish delete event: %s", e)

    def enqueue_writeback(self, item_id):
        qname = f"{self.ns}:writeback_queue"
        redis_key = self._key(item_id)
        self.r.rpush(qname, redis_key)
