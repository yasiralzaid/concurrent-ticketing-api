import os
import redis.asyncio as redis

# initialize async redis client
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
redis_db = redis.Redis(host=REDIS_HOST, port=6379, db=0, decode_responses=True)

async def get_redis():
    return redis_db