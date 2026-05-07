import redis
import time
from fastapi import Request, HTTPException

# Connect to Redis
r = redis.Redis(host='redis4API', port=6379, db=0)

# simple throttling func
async def rate_limiter(request: Request):
    ip = request.client.host
    block_key = f"blocked:{ip}"
    count_key = f"count:{ip}"

    # 1. Check if user is currently in the 2-minute penalty box
    if r.exists(block_key):
        raise HTTPException(status_code=429, detail="Too many requests. Locked for 2 minutes.")

    # 2. Increment request count for the current second
    current_ts = int(time.time())
    ts_key = f"{count_key}:{current_ts}"
    
    requests = r.incr(ts_key)
    if requests == 1:
        r.expire(ts_key, 1) # Clear the counter after 1 second

    # 3. If they hit 100 in a single second, trigger the 2-minute lock
    if requests > 100:
        r.set(block_key, "blocked", ex = 120)
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Locked for 2 minutes.")