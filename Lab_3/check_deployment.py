"""Запускает локальные сервисы, проверяет их работу и завершает процессы."""
import json
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

import grpc


ROOT = Path(__file__).resolve().parent
API = "http://127.0.0.1:8000"
RECOMMENDATIONS = "/api/v1/recommendations"


@contextmanager
def process(directory, *args):
    with subprocess.Popen([sys.executable, "-u", *args], cwd=directory) as server:
        try:
            yield
        finally:
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()


def run(directory, *args):
    subprocess.run([sys.executable, "-u", *args], cwd=directory, check=True, timeout=30)


def wait_for_grpc(port):
    with grpc.insecure_channel(f"127.0.0.1:{port}") as channel:
        grpc.channel_ready_future(channel).result(timeout=10)


def run_grpc_example(directory, port, server, *clients):
    with process(directory, server):
        wait_for_grpc(port)
        for client in clients:
            run(directory, client)


def request(route):
    try:
        with urlopen(API + route, timeout=5) as response:
            return response.status, response.read()
    except HTTPError as error:
        with error:
            return error.code, error.read()


def wait_for_http():
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        try:
            if request("/openapi.json")[0] == 200:
                return
        except URLError:
            pass
        time.sleep(0.25)
    raise TimeoutError("Marketplace не ответил на /openapi.json")


def check_marketplace():
    marketplace = ROOT / "microservices" / "marketplace"
    recommendations = ROOT / "microservices" / "recommendations"

    with process(marketplace, "-m", "uvicorn", "marketplace:app", "--port", "8000"):
        wait_for_http()
        with process(recommendations, "recommendations.py"):
            wait_for_grpc(50051)
            status, body = request(RECOMMENDATIONS + "?user_id=1&category=science_fiction&max_results=2")
            books = json.loads(body)
            assert status == 200 and len(books) == 2, (status, books)
            print("GET /api/v1/recommendations:", status, books)

            status, body = request(RECOMMENDATIONS + "?user_id=1&max_results=50")
            assert status == 422, (status, body)
            print("GET /api/v1/recommendations (max_results=50):", status)

            run(recommendations, "-m", "pytest", "-q")
            run(marketplace, "-m", "pytest", "-q")

        status, body = request(RECOMMENDATIONS + "?user_id=1")
        assert status == 503, (status, body)
        print("GET /api/v1/recommendations после остановки gRPC:", status, json.loads(body))


def main():
    run(ROOT, "protobuf_demo.py")
    run_grpc_example(ROOT / "greeter_initial", 50051, "greeter_server.py", "greeter_client.py")
    run_grpc_example(ROOT, 50051, "greeter_server.py", "greeter_client.py", "wrong_type_client.py")
    run_grpc_example(ROOT, 50053, "stats_server.py", "stats_client.py")
    run_grpc_example(ROOT, 50052, "library_server.py", "library_client.py")
    check_marketplace()


if __name__ == "__main__":
    main()
