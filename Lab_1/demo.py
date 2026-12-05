"""Проверка импорта модуля и пакета из указанного HTTP-каталога."""
import argparse
from contextlib import closing
import importlib
import sys

import activation_script

DEFAULT_URL = "http://127.0.0.1:8000"


def run_demo(base_url):
    for name in ("myremotemodule", "fib_package"):
        if importlib.util.find_spec(name) is not None:
            raise RuntimeError(f"До подключения сервера уже найден {name}")
        print(f"До добавления URL: {name} недоступен")

    sys.path.append(base_url)
    try:
        import myremotemodule
        import fib_package
        from fib_package import fibonacci

        package_url = f"{base_url.rstrip('/')}/fib_package"
        expected_origins = {
            myremotemodule: f"{base_url.rstrip('/')}/myremotemodule.py",
            fib_package: f"{package_url}/__init__.py",
            fibonacci: f"{package_url}/fibonacci.py",
        }
        for module, expected_origin in expected_origins.items():
            origin = module.__spec__.origin
            if origin != expected_origin:
                raise RuntimeError(f"Неожиданный источник {module.__name__}: {origin}")
            print(f"{module.__name__} загружен из {origin}")

        myremotemodule.myfoo()
        numbers = list(fib_package.FibIterator(limit=7))
        if numbers != [0, 1, 1, 2, 3, 5, 8] or fibonacci.FibGetItem()[6] != 8:
            raise RuntimeError("Проверка пакета Фибоначчи не прошла")
        print(f"Числа Фибоначчи: {numbers}")

        with closing(fib_package.fib_coroutine()) as coroutine:
            values = [next(coroutine), next(coroutine), coroutine.send(1)]
        if values != [0, 1, 0]:
            raise RuntimeError("Проверка корутины не прошла")
        print(f"Корутина после сброса: {values}")
    finally:
        sys.path.remove(base_url)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", default=DEFAULT_URL)
    args = parser.parse_args()
    try:
        run_demo(args.url)
    except ImportError as error:
        parser.exit(1, f"Ошибка импорта: {error}\n")
