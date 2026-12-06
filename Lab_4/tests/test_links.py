from hashlib import sha256

import pytest
from fastapi.testclient import TestClient
from redis import Redis

from url_shortener.app import app
from url_shortener.repository import MAX_ATTEMPTS

URL = "https://example.org/"
OTHER_URL = "https://example.com/"
BASE_URL = "http://localhost:8080"
TEST_REDIS_URL = "redis://127.0.0.1:6380/15"
INITIAL_CODE = sha256(URL.encode("utf-8")).hexdigest()[:6]


@pytest.fixture
def redis():
    with Redis.from_url(TEST_REDIS_URL, decode_responses=True) as connection:
        connection.flushdb()
        yield connection


@pytest.fixture
def client(redis, monkeypatch):
    monkeypatch.setenv("REDIS_URL", TEST_REDIS_URL)
    monkeypatch.setenv("BASE_URL", BASE_URL)
    with TestClient(app, follow_redirects=False) as test_client:
        yield test_client


def test_create_and_find(client, redis):
    response = client.post("/links", json={"url": URL})
    assert response.status_code == 201
    assert response.json() == {
        "code": INITIAL_CODE,
        "short_url": f"{BASE_URL}/{INITIAL_CODE}",
    }
    details = client.get(f"/links/{INITIAL_CODE}")
    assert details.status_code == 200
    assert details.json() == {"code": INITIAL_CODE, "url": URL}
    assert redis.get(f"link:{INITIAL_CODE}") == URL


def test_redirect(client):
    code = client.post("/links", json={"url": URL}).json()["code"]
    response = client.get(f"/{code}")
    assert response.status_code == 307
    assert response.headers["Location"] == URL


@pytest.mark.parametrize("body", [{}, {"url": "example"}, {"url": "ftp://example.org/"}])
def test_invalid_url(client, body):
    assert client.post("/links", json=body).status_code == 422


@pytest.mark.parametrize("path", ["/links/missing", "/missing"])
def test_missing_code(client, path):
    assert client.get(path).status_code == 404


def test_repeat(client):
    first = client.post("/links", json={"url": URL})
    second = client.post("/links", json={"url": URL})
    assert first.status_code == second.status_code == 201
    assert second.json() == first.json()


def test_collision(client, redis):
    redis.set(f"link:{INITIAL_CODE}", OTHER_URL)
    response = client.post("/links", json={"url": URL})
    assert response.status_code == 201
    code = response.json()["code"]
    assert code == f"{INITIAL_CODE}-1"
    assert client.get(f"/links/{code}").json() == {"code": code, "url": URL}
    assert redis.get(f"link:{INITIAL_CODE}") == OTHER_URL
    assert client.post("/links", json={"url": URL}).json()["code"] == code


def test_collision_limit(client, redis):
    for attempt in range(MAX_ATTEMPTS):
        code = INITIAL_CODE if attempt == 0 else f"{INITIAL_CODE}-{attempt}"
        redis.set(f"link:{code}", OTHER_URL)
    assert client.post("/links", json={"url": URL}).status_code == 503
    assert redis.get(f"link:{INITIAL_CODE}") == OTHER_URL
