"""Shared HTTP client: retries, backoff on 429/5xx, polite throttling, on-disk cache."""
from __future__ import annotations

import hashlib
import time
from pathlib import Path

import requests

from config.settings import HTTP_USER_AGENT, RAW


class ProviderError(RuntimeError):
    pass


class Http:
    def __init__(self, min_interval: float = 0.25, retries: int = 6, timeout: float = 30.0,
                 user_agent: str = HTTP_USER_AGENT):
        self.s = requests.Session()
        self.s.headers["User-Agent"] = user_agent
        self.min_interval, self.retries, self.timeout = min_interval, retries, timeout
        self._last = 0.0

    def get(self, url: str, params: dict | None = None, allow_404: bool = False) -> bytes | None:
        delay = 2.0
        for attempt in range(self.retries):
            wait = self.min_interval - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            try:
                r = self.s.get(url, params=params, timeout=self.timeout)
            except requests.RequestException as e:  # network blip: back off and retry
                err = str(e)
            else:
                if r.status_code == 200:
                    return r.content
                if r.status_code == 404 and allow_404:
                    return None
                err = f"HTTP {r.status_code}"
                if r.status_code not in (429, 500, 502, 503, 504):
                    raise ProviderError(f"{url}: {err}")
            time.sleep(delay)
            delay = min(delay * 2, 60)
        raise ProviderError(f"{url}: gave up after {self.retries} attempts ({err})")


def cached_get(http: Http, url: str, subdir: str, params: dict | None = None,
               allow_404: bool = False, refresh: bool = False) -> bytes | None:
    """GET with a permanent disk cache. 404s are cached as empty marker files."""
    key = hashlib.sha1((url + repr(sorted((params or {}).items()))).encode()).hexdigest()
    path = RAW / subdir / key[:2] / key
    miss = path.with_suffix(".404")
    if not refresh:
        if path.exists():
            return path.read_bytes()
        if miss.exists():
            return None
    data = http.get(url, params=params, allow_404=allow_404)
    path.parent.mkdir(parents=True, exist_ok=True)
    if data is None:
        miss.touch()
    else:
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(data)
        tmp.replace(path)  # atomic: an interrupted run never leaves a half file
    return data



__all__ = ["Http", "ProviderError", "cached_get"]
