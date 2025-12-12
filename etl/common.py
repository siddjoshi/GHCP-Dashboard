import time
from typing import Dict, Optional, Tuple

import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type


class RateLimitError(Exception):
    pass


def _sleep_until_reset(headers: Dict[str, str]) -> None:
    reset = int(headers.get("X-RateLimit-Reset", time.time() + 60))
    sleep_for = max(reset - time.time(), 5)
    time.sleep(sleep_for)


@retry(
    retry=retry_if_exception_type((requests.HTTPError, RateLimitError)),
    wait=wait_exponential(multiplier=1, min=2, max=60),
    stop=stop_after_attempt(5),
)
def gh_get(url: str, token: str, params: Optional[Dict] = None) -> Tuple[Dict, Optional[str]]:
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github+json",
    }
    resp = requests.get(url, headers=headers, params=params or {}, timeout=30)
    if resp.status_code == 403 and "rate limit" in resp.text.lower():
        _sleep_until_reset(resp.headers)
        raise RateLimitError("Hit GitHub rate limit; retrying")
    resp.raise_for_status()
    next_link = resp.links.get("next", {}).get("url")
    return resp.json(), next_link


def fetch_paginated(url: str, token: str, params: Optional[Dict] = None):
    data = []
    next_url = url
    while next_url:
        page, next_url = gh_get(next_url, token, params)
        if isinstance(page, list):
            data.extend(page)
        else:
            data.append(page)
    return data

