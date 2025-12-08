from dependencies.redis import get_redis_client, clear_all_cache, delete_cache_pattern
from schemas.response_schema import ResponseSchema
from fastapi import APIRouter, Query

router = APIRouter(prefix="/cache", tags=["Cache Management"])


@router.get("/health")
async def cache_health():
    """Check Redis connection health."""
    redis = get_redis_client()
    
    if redis is None:
        return ResponseSchema(
            status_code=503,
            message="Redis is not available",
            data={"connected": False}
        )
    
    try:
        await redis.ping()
        info = await redis.info("stats")
        
        return ResponseSchema(
            status_code=200,
            message="Redis is healthy",
            data={
                "connected": True,
                "total_connections_received": info.get("total_connections_received", 0),
                "total_commands_processed": info.get("total_commands_processed", 0),
                "instantaneous_ops_per_sec": info.get("instantaneous_ops_per_sec", 0),
            }
        )
    except Exception as e:
        return ResponseSchema(
            status_code=500,
            message=f"Redis health check failed: {str(e)}",
            data={"connected": False}
        )


@router.delete("/clear")
async def clear_cache(pattern: str = Query(None, description="Pattern to match keys (e.g., 'recommendations:*')")):
    """
    Clear cache entries. 
    - If pattern is provided, clears matching keys
    - If no pattern, clears ALL cache (use with caution)
    """
    redis = get_redis_client()
    
    if redis is None:
        return ResponseSchema(
            status_code=503,
            message="Redis is not available"
        )
    
    try:
        if pattern:
            deleted = await delete_cache_pattern(pattern)
            return ResponseSchema(
                status_code=200,
                message=f"Cleared {deleted} cache entries matching pattern '{pattern}'",
                data={"deleted_keys": deleted, "pattern": pattern}
            )
        else:
            success = await clear_all_cache()
            if success:
                return ResponseSchema(
                    status_code=200,
                    message="All cache cleared successfully",
                    data={"cleared": "all"}
                )
            else:
                return ResponseSchema(
                    status_code=500,
                    message="Failed to clear cache"
                )
    except Exception as e:
        return ResponseSchema(
            status_code=500,
            message=f"Error clearing cache: {str(e)}"
        )


@router.get("/stats")
async def cache_stats():
    """Get Redis cache statistics."""
    redis = get_redis_client()
    
    if redis is None:
        return ResponseSchema(
            status_code=503,
            message="Redis is not available",
            data={"connected": False}
        )
    
    try:
        info = await redis.info()
        memory_info = await redis.info("memory")
        
        stats = {
            "redis_version": info.get("redis_version"),
            "connected_clients": info.get("connected_clients", 0),
            "used_memory_human": memory_info.get("used_memory_human", "N/A"),
            "used_memory_peak_human": memory_info.get("used_memory_peak_human", "N/A"),
            "total_keys": await redis.dbsize(),
            "keyspace_hits": info.get("keyspace_hits", 0),
            "keyspace_misses": info.get("keyspace_misses", 0),
            "uptime_in_days": info.get("uptime_in_days", 0),
        }
        
        # Calculate hit rate
        hits = stats["keyspace_hits"]
        misses = stats["keyspace_misses"]
        total = hits + misses
        hit_rate = (hits / total * 100) if total > 0 else 0
        stats["cache_hit_rate"] = f"{hit_rate:.2f}%"
        
        return ResponseSchema(
            status_code=200,
            message="Cache statistics retrieved successfully",
            data=stats
        )
    except Exception as e:
        return ResponseSchema(
            status_code=500,
            message=f"Error retrieving cache stats: {str(e)}"
        )
