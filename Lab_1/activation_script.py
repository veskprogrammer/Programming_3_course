"""Импорт Python-модулей и пакетов из каталога, доступного по HTTP."""
import importlib
import sys
from importlib.abc import Loader, PathEntryFinder
from importlib.util import spec_from_loader
from urllib.parse import urlsplit

import requests


def fetch_source(url):
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 404:
            return None
        response.raise_for_status()
    except requests.RequestException as error:
        raise ImportError(f"Не удалось получить {url}: {error}") from error
    return response.content


class URLLoader(Loader):
    def __init__(self, source):
        self.source = source

    def exec_module(self, module):
        code = compile(self.source, module.__spec__.origin, "exec")
        exec(code, module.__dict__)


class URLFinder(PathEntryFinder):
    def __init__(self, base_url):
        self.base_url = base_url.rstrip("/")

    def find_spec(self, fullname, target=None):
        name = fullname.rsplit(".", 1)[-1]
        if not name.isidentifier():
            return None

        package_url = f"{self.base_url}/{name}"
        for origin, is_package in (
            (f"{package_url}/__init__.py", True),
            (f"{package_url}.py", False),
        ):
            source = fetch_source(origin)
            if source is None:
                continue

            spec = spec_from_loader(
                fullname, URLLoader(source), origin=origin, is_package=is_package
            )
            spec.has_location = True
            if is_package:
                spec.submodule_search_locations.append(package_url)
            return spec

        return None


def url_hook(path_entry):
    url = urlsplit(path_entry)
    if url.scheme not in ("http", "https") or not url.netloc:
        raise ImportError
    return URLFinder(path_entry)


if url_hook not in sys.path_hooks:
    sys.path_hooks.append(url_hook)
    importlib.invalidate_caches()
