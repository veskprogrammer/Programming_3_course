from redis.asyncio import Redis


class RedisClient:
    def __init__(self, url: str) -> None:
        self.connection = Redis.from_url(
            url, decode_responses=True, socket_connect_timeout=3, socket_timeout=3
        )

    async def get(self, key: str) -> str | None:
        return await self.connection.get(key)

    async def set_if_absent(self, key: str, value: str) -> bool:
        return bool(await self.connection.set(key, value, nx=True))

    async def close(self) -> None:
        await self.connection.aclose()
