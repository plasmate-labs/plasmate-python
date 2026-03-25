"""Fetch web pages via Plasmate CLI and return parsed SOM data."""

from __future__ import annotations

import json
import subprocess
from typing import Any


class PlasmateError(Exception):
    """Raised when Plasmate CLI fails."""

    def __init__(self, message: str, returncode: int | None = None, stderr: str = ""):
        super().__init__(message)
        self.returncode = returncode
        self.stderr = stderr


class PlasmateBinaryNotFoundError(PlasmateError):
    """Raised when the Plasmate CLI binary is not found."""

    def __init__(self, binary: str = "plasmate"):
        super().__init__(
            f"Plasmate binary '{binary}' not found. "
            f"Install with: cargo install plasmate"
        )


def fetch(
    url: str,
    *,
    timeout: int = 30,
    javascript: bool = True,
    format: str = "json",
    binary: str = "plasmate",
    extra_args: list[str] | None = None,
) -> dict[str, Any]:
    """Fetch a URL using Plasmate and return the parsed SOM.

    Args:
        url: The URL to fetch.
        timeout: Timeout in seconds for the Plasmate CLI. Default: 30.
        javascript: Enable JavaScript rendering. Default: True.
        format: Output format ('json' or 'text'). Default: 'json'.
        binary: Path to the plasmate binary. Default: 'plasmate'.
        extra_args: Additional CLI arguments.

    Returns:
        Parsed SOM dictionary.

    Raises:
        PlasmateError: If plasmate returns a non-zero exit code.
        PlasmateBinaryNotFoundError: If the plasmate binary is not found.
        json.JSONDecodeError: If the output is not valid JSON.

    Example::

        from plasmate_scraper import fetch

        som = fetch("https://example.com")
        print(som['title'])
        print(som['regions'])
    """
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
        raise PlasmateError(
            f"Plasmate timed out after {timeout}s fetching {url}",
            returncode=None,
            stderr="",
        )

    if result.returncode != 0:
        raise PlasmateError(
            f"Plasmate exited with code {result.returncode} for {url}: {result.stderr.strip()}",
            returncode=result.returncode,
            stderr=result.stderr,
        )

    if format == "text":
        return {"text": result.stdout, "url": url}

    return json.loads(result.stdout)


def fetch_text(
    url: str,
    *,
    timeout: int = 30,
    javascript: bool = True,
    binary: str = "plasmate",
) -> str:
    """Fetch a URL and return plain text content.

    Convenience wrapper around fetch() with format='text'.

    Args:
        url: The URL to fetch.
        timeout: Timeout in seconds.
        javascript: Enable JavaScript rendering.
        binary: Path to the plasmate binary.

    Returns:
        Plain text content of the page.
    """
    result = fetch(url, timeout=timeout, javascript=javascript, format="text", binary=binary)
    return result.get("text", "")
