from redis import Redis
from ingestion.config import Settings
r = Redis.from_url(Settings.REDIS_URL)
name = "cache:next_id"
i = r.incr(name)
print(name, i)