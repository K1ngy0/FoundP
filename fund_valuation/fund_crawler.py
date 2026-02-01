import concurrent.futures
import time
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional

import requests
from bs4 import BeautifulSoup

from .config import get_config
from .logger import get_logger

logger = get_logger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


@dataclass
class FundInfo:
    code: str
    name: str
    nav: float
    change_rate: float
    timestamp: str


class FundCrawler:
    def __init__(self) -> None:
        config = get_config()
        self.cache_ttl = config.cache_ttl_seconds
        self.max_retries = config.max_retries
        self.request_timeout = config.request_timeout
        self._cache: Dict[str, Dict[str, Any]] = {}

    def _is_cached(self, code: str) -> Optional[FundInfo]:
        cached = self._cache.get(code)
        if not cached:
            return None
        if time.time() - cached["timestamp"] > self.cache_ttl:
            return None
        return cached["data"]

    def _cache_result(self, code: str, data: FundInfo) -> None:
        self._cache[code] = {"timestamp": time.time(), "data": data}

    def _request(self, url: str) -> str:
        for attempt in range(1, self.max_retries + 1):
            try:
                response = requests.get(url, headers=HEADERS, timeout=self.request_timeout)
                response.raise_for_status()
                return response.text
            except requests.RequestException as exc:
                logger.warning("Request failed (%s/%s): %s", attempt, self.max_retries, exc)
                time.sleep(1)
        raise RuntimeError(f"Failed to fetch {url}")

    def fetch_fund(self, code: str) -> FundInfo:
        cached = self._is_cached(code)
        if cached:
            return cached
        url = f"https://fund.eastmoney.com/{code}.html"
        html = self._request(url)
        soup = BeautifulSoup(html, "html.parser")
        name = soup.select_one("div.fundDetail-tit").get_text(strip=True)
        nav_element = soup.select_one("span#gz_gsz")
        change_element = soup.select_one("span#gz_gszzl")
        time_element = soup.select_one("span#gz_gztime")
        if not nav_element or not change_element or not time_element:
            raise RuntimeError("Unable to parse fund data")
        nav = float(nav_element.get_text(strip=True))
        change_rate = float(change_element.get_text(strip=True).replace("%", ""))
        timestamp = time_element.get_text(strip=True)
        info = FundInfo(code=code, name=name, nav=nav, change_rate=change_rate, timestamp=timestamp)
        self._cache_result(code, info)
        return info

    def fetch_funds(self, codes: Iterable[str]) -> List[FundInfo]:
        results: List[FundInfo] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            future_map = {executor.submit(self.fetch_fund, code): code for code in codes}
            for future in concurrent.futures.as_completed(future_map):
                code = future_map[future]
                try:
                    results.append(future.result())
                except Exception as exc:
                    logger.error("Failed to fetch %s: %s", code, exc)
        return results
