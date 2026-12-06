import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, HttpUrl
from redis.exceptions import RedisError

from .redis_client import RedisClient
from .repository import CodeAllocationError, LinkRepository


class LinkCreate(BaseModel):
    url: HttpUrl


class LinkCreated(BaseModel):
    code: str
    short_url: str


class LinkDetails(BaseModel):
    code: str
    url: HttpUrl


@asynccontextmanager
async def lifespan(app: FastAPI):
    redis = RedisClient(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
    try:
        app.state.links = LinkRepository(redis)
        app.state.base_url = os.getenv("BASE_URL", "http://localhost:8080").rstrip("/")
        yield
    finally:
        await redis.close()


app = FastAPI(title="URL Shortener", lifespan=lifespan)


@app.exception_handler(RedisError)
async def redis_unavailable(request: Request, error: RedisError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "Redis unavailable"})


@app.post("/links", status_code=201, responses={503: {"description": "Service unavailable"}})
async def create_link(data: LinkCreate, request: Request) -> LinkCreated:
    try:
        code = await request.app.state.links.create(str(data.url))
    except CodeAllocationError as error:
        raise HTTPException(503, "Unable to allocate a short code") from error
    return LinkCreated(code=code, short_url=f"{request.app.state.base_url}/{code}")


async def find_url(request: Request, code: str) -> str:
    url = await request.app.state.links.find(code)
    if url is None:
        raise HTTPException(404, "Link not found")
    return url


@app.get("/links/{code}", responses={404: {"description": "Link not found"}})
async def get_link(code: str, request: Request) -> LinkDetails:
    return LinkDetails(code=code, url=await find_url(request, code))


@app.get("/{code}", response_class=RedirectResponse, status_code=307,
         responses={404: {"description": "Link not found"}})
async def redirect_link(code: str, request: Request) -> RedirectResponse:
    return RedirectResponse(await find_url(request, code), status_code=307)
