"""Batch fetch multiple URLs concurrently using Plasmate."""

from __future__ import annotations

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from plasmate_scraper.fetch import PlasmateError, PlasmateBinaryNotFoundError


def _fetch_one(
    url: str,
    timeout: int,
    javascript: bool,
    format: str,
    binary: str,
    extra_args: list[str] | None,
) -> dict[str, Any]:
    """Fetch a single URL (internal helper for thread pool)."""
    cmd = [binary, "fetch"]

    if format == "text":
        cmd.append("--format=text")

    if not javascript:
        cmd.append("--no-js")

    if extra_args:
        cmd.extend(extra_args)

    cmd.append(url)

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except FileNotFoundError:
        raise PlasmateBinaryNotFoundError(binary)
    except subprocess.TimeoutExpired:
        raise PlasmateError(f"Timed out after {timeout}s: {url}")

    if result.returncode != 0:
        raise PlasmateError(
            f"Exit code {result.returncode} for {url}: {result.stderr.strip()}",
            returncode=result.returncode,
            stderr=result.stderr,
        )

    if format == "text":
        return {"text": result.stdout, "url": url}

    return json.loads(result.stdout)


def batch_fetch(
    urls: list[str],
    *,
    max_concurrent: int = 5,
    timeout: int = 30,
    javascript: bool = True,
    format: str = "json",
    binary: str = "plasmate",
    extra_args: list[str] | None = None,
    raise_on_error: bool = False,
) -> list[dict[str, Any]]:
    """Fetch multiple URLs concurrently using Plasmate.

    Args:
        urls: List of URLs to fetch.
        max_concurrent: Maximum number of concurrent fetches. Default: 5.
        timeout: Timeout per URL in seconds. Default: 30.
        javascript: Enable JavaScript rendering. Default: True.
        format: Output format ('json' or 'text'). Default: 'json'.
        binary: Path to the plasmate binary. Default: 'plasmate'.
        extra_args: Additional CLI arguments.
        raise_on_error: If True, raise on first error. If False, errors
            are returned as dicts with 'error' and 'url' keys. Default: False.

    Returns:
        List of SOM dicts (or error dicts if raise_on_error=False).
        Order matches the input URL list.

    Example::

        from plasmate_scraper import batch_fetch

        results = batch_fetch([
            "https://example.com",
            "https://httpbin.org/html",
        ], max_concurrent=10)

        for som in results:
            if 'error' in som:
                print(f"Failed: {som['url']} — {som['error']}")
            else:
                print(f"Got: {som.get('title', 'untitled')}")
    """
    results: dict[int, dict[str, Any]] = {}

    with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
        future_to_index = {}
        for i, url in enumerate(urls):
            future = executor.submit(
                _fetch_one, url, timeout, javascript, format, binary, extra_args
            )
            future_to_index[future] = (i, url)

        for future in as_completed(future_to_index):
            idx, url = future_to_index[future]
            try:
                results[idx] = future.result()
            except Exception as exc:
                if raise_on_error:
                    raise
                results[idx] = {"url": url, "error": str(exc)}

    # Return in original order
    return [results[i] for i in range(len(urls))]
