import redis.asyncio as redis
from typing import Optional
import json
from app.core.config import settings


class RedisClient:
    _instance: Optional[redis.Redis] = None
    
    @classmethod
    async def get_client(cls) -> redis.Redis:
        """Get or create Redis client instance"""
        if cls._instance is None:
            cls._instance = await redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True
            )
        return cls._instance
    
    @classmethod
    async def close(cls):
        """Close Redis connection"""
        if cls._instance:
            await cls._instance.close()
            cls._instance = None


async def get_redis() -> redis.Redis:
    """Dependency for getting Redis client"""
    return await RedisClient.get_client()


class CacheManager:
    """Manager for caching user balance and subscription data"""
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.ttl = settings.CACHE_TTL
    
    def _get_user_balance_key(self, user_id: str) -> str:
        return f"user:balance:{user_id}"
    
    def _get_user_subscription_key(self, user_id: str) -> str:
        return f"user:subscription:{user_id}"
    
    async def get_user_balance(self, user_id: str) -> Optional[int]:
        """Get cached user balance"""
        key = self._get_user_balance_key(user_id)
        balance = await self.redis.get(key)
        return int(balance) if balance else None
    
    async def set_user_balance(self, user_id: str, balance: int):
        """Cache user balance"""
        key = self._get_user_balance_key(user_id)
        await self.redis.setex(key, self.ttl, str(balance))
    
    async def invalidate_user_balance(self, user_id: str):
        """Invalidate cached user balance"""
        key = self._get_user_balance_key(user_id)
        await self.redis.delete(key)
    
    async def get_user_subscription(self, user_id: str) -> Optional[dict]:
        """Get cached user subscription"""
        key = self._get_user_subscription_key(user_id)
        data = await self.redis.get(key)
        return json.loads(data) if data else None
    
    async def set_user_subscription(self, user_id: str, subscription_data: dict):
        """Cache user subscription"""
        key = self._get_user_subscription_key(user_id)
        await self.redis.setex(key, self.ttl, json.dumps(subscription_data))
    
    async def invalidate_user_subscription(self, user_id: str):
        """Invalidate cached user subscription"""
        key = self._get_user_subscription_key(user_id)
        await self.redis.delete(key)
    
    async def invalidate_user_cache(self, user_id: str):
        """Invalidate all user cache"""
        await self.invalidate_user_balance(user_id)
        await self.invalidate_user_subscription(user_id)
