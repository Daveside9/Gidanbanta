"""
Redis Client Configuration
For caching, sessions, and real-time data
"""
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)

# Try to import Redis, fallback to None if not available
try:
    import redis
    
    # Main Redis client
    redis_client = redis.from_url(
        settings.REDIS_URL,
        decode_responses=True
    )
    
    # Test connection
    redis_client.ping()
    logger.info("Redis connected successfully")
    
    # Chat-specific Redis client
    chat_redis = redis.from_url(
        settings.REDIS_URL,
        db=settings.REDIS_CHAT_DB,
        decode_responses=True
    )
    
    # Session Redis client
    session_redis = redis.from_url(
        settings.REDIS_URL,
        db=settings.REDIS_SESSION_DB,
        decode_responses=True
    )
    
except ImportError as e:
    logger.warning(f"Redis module not available: {e}")
    redis_client = None
    chat_redis = None
    session_redis = None
except Exception as e:
    logger.warning(f"Redis connection failed: {e}")
    redis_client = None
    chat_redis = None
    session_redis = None

def get_redis():
    """Dependency for Redis client"""
    return redis_client
