from hashlib import sha256

from .redis_client import RedisClient

MAX_ATTEMPTS = 32


class CodeAllocationError(Exception):
    pass


class LinkRepository:
    def __init__(self, redis: RedisClient) -> None:
        self.redis = redis

    async def create(self, url: str) -> str:
        initial = sha256(url.encode("utf-8")).hexdigest()[:6]
        for attempt in range(MAX_ATTEMPTS):
            code = initial if attempt == 0 else f"{initial}-{attempt}"
            if await self.redis.set_if_absent(f"link:{code}", url):
                return code
            if await self.find(code) == url:
                return code
        raise CodeAllocationError

    async def find(self, code: str) -> str | None:
        return await self.redis.get(f"link:{code}")
