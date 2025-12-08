import os
import redis.asyncio as aioredis
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

# Global Redis client instance
redis_client: Optional[aioredis.Redis] = None


async def init_redis():
    """Initialize Redis connection."""
    global redis_client
    
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    try:
        redis_client = await aioredis.from_url(
            redis_url,
            encoding="utf-8",
            decode_responses=True,
            max_connections=10,
        )
        # Test connection
        await redis_client.ping()
        print(f"✅ Redis connected successfully: {redis_url}")
        return redis_client
    except Exception as e:
        print(f"⚠️  Redis connection failed: {e}")
        print("⚠️  Application will run without caching")
        redis_client = None
        return None


async def close_redis():
    """Close Redis connection."""
    global redis_client
    if redis_client:
        await redis_client.close()
        print("Redis connection closed")


def get_redis_client() -> Optional[aioredis.Redis]:
    """Dependency to get Redis client."""
    return redis_client


async def get_cache(key: str) -> Optional[str]:
    """Get value from Redis cache."""
    if not redis_client:
        return None
    
    try:
        return await redis_client.get(key)
    except Exception as e:
        print(f"Redis get error: {e}")
        return None


async def set_cache(key: str, value: str, expire: int = 300) -> bool:
    """Set value in Redis cache with expiration time (default: 5 minutes)."""
    if not redis_client:
        return False
    
    try:
        await redis_client.setex(key, expire, value)
        return True
    except Exception as e:
        print(f"Redis set error: {e}")
        return False


async def delete_cache(key: str) -> bool:
    """Delete a key from Redis cache."""
    if not redis_client:
        return False
    
    try:
        await redis_client.delete(key)
        return True
    except Exception as e:
        print(f"Redis delete error: {e}")
        return False


async def delete_cache_pattern(pattern: str) -> int:
    """Delete all keys matching a pattern."""
    if not redis_client:
        return 0
    
    try:
        keys = []
        async for key in redis_client.scan_iter(match=pattern):
            keys.append(key)
        
        if keys:
            return await redis_client.delete(*keys)
        return 0
    except Exception as e:
        print(f"Redis pattern delete error: {e}")
        return 0


async def clear_all_cache() -> bool:
    """Clear all cache (use with caution)."""
    if not redis_client:
        return False
    
    try:
        await redis_client.flushdb()
        return True
    except Exception as e:
        print(f"Redis flush error: {e}")
        return False
