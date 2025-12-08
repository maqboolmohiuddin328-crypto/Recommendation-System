import json
import hashlib
from typing import Callable, Optional, Any
from functools import wraps
from dependencies.redis import get_cache, set_cache, delete_cache_pattern


def generate_cache_key(prefix: str, *args, **kwargs) -> str:
    """
    Generate a consistent cache key from function arguments.
    
    Args:
        prefix: Cache key prefix (e.g., 'recommendations', 'titles')
        *args: Positional arguments
        **kwargs: Keyword arguments
    
    Returns:
        A unique cache key string
    """
    # Create a string representation of args and kwargs
    key_parts = [prefix]
    
    for arg in args:
        key_parts.append(str(arg))
    
    for k, v in sorted(kwargs.items()):
        if k not in ['supabase', 'redis']:  # Exclude dependency injections
            key_parts.append(f"{k}={v}")
    
    cache_key = ":".join(key_parts)
    
    # If key is too long, hash it
    if len(cache_key) > 200:
        hash_suffix = hashlib.md5(cache_key.encode()).hexdigest()
        cache_key = f"{prefix}:{hash_suffix}"
    
    return cache_key


def cache_response(prefix: str, expire: int = 300):
    """
    Decorator to cache function responses in Redis.
    
    Args:
        prefix: Cache key prefix
        expire: Expiration time in seconds (default: 5 minutes)
    
    Usage:
        @cache_response("recommendations", expire=600)
        async def get_recommendations(profile_id: str):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = generate_cache_key(prefix, *args, **kwargs)
            
            # Try to get from cache
            cached_data = await get_cache(cache_key)
            if cached_data:
                try:
                    return json.loads(cached_data)
                except json.JSONDecodeError:
                    pass  # If decode fails, proceed to fetch fresh data
            
            # Call the actual function
            result = await func(*args, **kwargs)
            
            # Cache the result if it's successful
            if result and hasattr(result, 'status_code') and result.status_code == 200:
                try:
                    # Serialize the response
                    if hasattr(result, 'model_dump'):
                        cached_value = json.dumps(result.model_dump())
                    else:
                        cached_value = json.dumps(result)
                    
                    await set_cache(cache_key, cached_value, expire)
                except (TypeError, ValueError) as e:
                    print(f"Failed to cache response: {e}")
            
            return result
        
        return wrapper
    return decorator


async def invalidate_cache(pattern: str) -> int:
    """
    Invalidate cache entries matching a pattern.
    
    Args:
        pattern: Redis key pattern (e.g., 'recommendations:*', 'titles:*')
    
    Returns:
        Number of keys deleted
    """
    return await delete_cache_pattern(pattern)


def get_cache_key_for_profile(prefix: str, profile_id: str, **params) -> str:
    """
    Generate a cache key for profile-specific data.
    
    Args:
        prefix: Cache key prefix
        profile_id: User profile ID
        **params: Additional parameters (page, limit, etc.)
    
    Returns:
        Cache key string
    """
    return generate_cache_key(prefix, profile_id, **params)


def get_cache_key_for_list(prefix: str, page: int = 1, limit: int = 20, **filters) -> str:
    """
    Generate a cache key for paginated list endpoints.
    
    Args:
        prefix: Cache key prefix
        page: Page number
        limit: Items per page
        **filters: Additional filters
    
    Returns:
        Cache key string
    """
    return generate_cache_key(prefix, page=page, limit=limit, **filters)
