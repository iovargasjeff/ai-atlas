from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from random import uniform
from time import sleep

import httpx

MAX_BYTES = 10 * 1024 * 1024
RETRYABLE = {429, 500, 502, 503, 504}


class ExtractError(Exception):
    """Safe error category for logs and stored run reports."""


def _retry_delay(value: str | None, attempt: int) -> float:
    if not value:
        return min(2.0**attempt + uniform(0, 0.25), 10.0)
    try:
        return max(float(value), 0)
    except ValueError:
        try:
            return max(
                (parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds(), 0
            )
        except (TypeError, ValueError):
            return min(2.0**attempt + uniform(0, 0.25), 10.0)


def fetch(
    client: httpx.Client, url: str, headers: dict[str, str] | None = None
) -> bytes:
    for attempt in range(3):
        delay = _retry_delay(None, attempt)
        try:
            with client.stream(
                "GET", url, headers=headers, timeout=20, follow_redirects=False
            ) as response:
                if response.is_success:
                    payload = bytearray()
                    for chunk in response.iter_bytes():
                        payload.extend(chunk)
                        if len(payload) > MAX_BYTES:
                            raise ExtractError("response_size_limit")
                    return bytes(payload)
                if response.status_code not in RETRYABLE or attempt == 2:
                    raise ExtractError(f"http_{response.status_code}")
                delay = _retry_delay(response.headers.get("Retry-After"), attempt)
                if delay > 10:
                    raise ExtractError(f"http_{response.status_code}_retry_deferred")
        except httpx.TimeoutException as error:
            if attempt == 2:
                raise ExtractError("timeout") from error
        except httpx.RequestError as error:
            raise ExtractError("network_error") from error
        sleep(delay)
    raise ExtractError("retry_exhausted")
