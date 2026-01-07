from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable, Iterator, Optional
import collections
import concurrent.futures
import logging
import threading
import time
import urllib.parse
import urllib.robotparser

import requests
from bs4 import BeautifulSoup

from .config import AppConfig

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class CrawlResult:
    url: str
    html: str
    fetched_at: datetime


class RobotsCache:
    def __init__(self, user_agent: str, timeout: float) -> None:
        self._user_agent = user_agent
        self._timeout = timeout
        self._cache: dict[str, urllib.robotparser.RobotFileParser] = {}
        self._lock = threading.Lock()

    def can_fetch(self, url: str) -> bool:
        parsed = urllib.parse.urlparse(url)
        base = f"{parsed.scheme}://{parsed.netloc}"
        with self._lock:
            parser = self._cache.get(base)
        if parser is None:
            parser = urllib.robotparser.RobotFileParser()
            parser.set_url(urllib.parse.urljoin(base, "/robots.txt"))
            try:
                parser.read()
            except Exception as exc:
                logger.warning("Failed to read robots.txt for %s: %s", base, exc)
            with self._lock:
                self._cache[base] = parser
        return parser.can_fetch(self._user_agent, url)


class DomainThrottle:
    def __init__(self, min_delay: float) -> None:
        self._min_delay = min_delay
        self._last_access: dict[str, float] = {}
        self._lock = threading.Lock()

    def wait(self, domain: str) -> None:
        with self._lock:
            last_time = self._last_access.get(domain, 0.0)
            now = time.time()
            wait_for = max(0.0, self._min_delay - (now - last_time))
            if wait_for > 0:
                time.sleep(wait_for)
            self._last_access[domain] = time.time()


class Crawler:
    def __init__(self, config: AppConfig) -> None:
        self._config = config
        self._robots = RobotsCache(config.user_agent, config.timeout_seconds)
        self._throttle = DomainThrottle(config.per_domain_delay)

    def crawl(self, start_urls: Iterable[str]) -> Iterator[CrawlResult]:
        queue: collections.deque[tuple[str, int]] = collections.deque()
        seen: set[str] = set()
        for url in start_urls:
            normalized = self._normalize_url(url)
            if normalized and normalized not in seen:
                queue.append((normalized, 0))
                seen.add(normalized)

        in_flight: dict[concurrent.futures.Future[str | None], tuple[str, int]] = {}
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=self._config.concurrency
        ) as executor:
            while queue or in_flight:
                while queue and len(in_flight) < self._config.concurrency:
                    url, depth = queue.popleft()
                    if depth > self._config.max_depth:
                        continue
                    future = executor.submit(self._fetch_if_allowed, url)
                    in_flight[future] = (url, depth)

                if not in_flight:
                    continue

                done, _ = concurrent.futures.wait(
                    in_flight, return_when=concurrent.futures.FIRST_COMPLETED
                )
                for future in done:
                    url, depth = in_flight.pop(future)
                    html = future.result()
                    if html is None:
                        continue
                    yield CrawlResult(
                        url=url,
                        html=html,
                        fetched_at=datetime.now(timezone.utc),
                    )
                    if depth >= self._config.max_depth:
                        continue
                    for link in self._extract_links(url, html):
                        if link not in seen and self._is_allowed(link):
                            seen.add(link)
                            queue.append((link, depth + 1))

    def _fetch_if_allowed(self, url: str) -> Optional[str]:
        if self._config.respect_robots and not self._robots.can_fetch(url):
            logger.info("Blocked by robots.txt: %s", url)
            return None
        return self._fetch_with_retries(url)

    def _fetch_with_retries(self, url: str) -> Optional[str]:
        parsed = urllib.parse.urlparse(url)
        self._throttle.wait(parsed.netloc)
        for attempt in range(self._config.max_retries + 1):
            try:
                response = requests.get(
                    url,
                    timeout=self._config.timeout_seconds,
                    headers={"User-Agent": self._config.user_agent},
                )
                if response.status_code >= 400:
                    raise requests.HTTPError(
                        f"HTTP {response.status_code} for {url}",
                        response=response,
                    )
                response.encoding = response.apparent_encoding or response.encoding
                return response.text
            except Exception as exc:
                if attempt >= self._config.max_retries:
                    logger.warning("Failed to fetch %s: %s", url, exc)
                    return None
                backoff = self._config.backoff_factor * (2 ** attempt)
                time.sleep(backoff)
        return None

    def _extract_links(self, base_url: str, html: str) -> Iterable[str]:
        soup = BeautifulSoup(html, "lxml")
        for anchor in soup.find_all("a", href=True):
            href = anchor["href"].strip()
            normalized = self._normalize_url(urllib.parse.urljoin(base_url, href))
            if normalized:
                yield normalized

    def _normalize_url(self, url: str) -> Optional[str]:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in {"http", "https"}:
            return None
        normalized = parsed._replace(fragment="").geturl()
        return normalized

    def _is_allowed(self, url: str) -> bool:
        if not self._config.allowed_domains:
            return True
        parsed = urllib.parse.urlparse(url)
        return parsed.netloc in self._config.allowed_domains
