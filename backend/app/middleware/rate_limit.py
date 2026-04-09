"""
Rate Limiting Middleware
Implements rate limiting for API endpoints using Redis
"""
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request, Response
from fastapi.responses import JSONResponse
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)

# Try to use Redis, fallback to memory storage
try:
    import redis
    redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
    redis_client.ping()  # Test connection
    storage_uri = settings.REDIS_URL
    logger.info("Using Redis for rate limiting")
except Exception as e:
    logger.warning(f"Redis not available, falling back to memory: {e}")
    storage_uri = "memory://"

# Initialize limiter with Redis or memory storage
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["1000/hour", "100/minute"],  # More restrictive defaults
    storage_uri=storage_uri,
    strategy="fixed-window"
)

async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> Response:
    """
    Custom handler for rate limit exceeded
    """
    client_ip = get_remote_address(request)
    endpoint = request.url.path
    
    logger.warning(f"Rate limit exceeded for {client_ip} on {endpoint}")
    
    return JSONResponse(
        status_code=429,
        content={
            "error": "Rate limit exceeded",
            "message": "Too many requests. Please slow down and try again later.",
            "retry_after": exc.detail,
            "endpoint": endpoint
        },
        headers={"Retry-After": str(exc.detail)}
    )
