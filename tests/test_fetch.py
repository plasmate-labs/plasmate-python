"""Tests for plasmate-scraper fetch, extract, and batch modules."""

import json
import subprocess
from unittest.mock import MagicMock, patch

import pytest

from plasmate_scraper.batch import batch_fetch
from plasmate_scraper.extract import (
    extract_by_role,
    extract_headings,
    extract_images,
    extract_links,
    extract_tables,
    extract_text,
)
from plasmate_scraper.fetch import (
    PlasmateError,
    PlasmateBinaryNotFoundError,
    fetch,
    fetch_text,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SAMPLE_SOM = {
    "url": "https://example.com",
    "title": "Example Domain",
    "regions": [
        {
            "role": "navigation",
            "elements": [
                {"role": "link", "text": "Home", "attrs": {"href": "/"}},
                {"role": "link", "text": "About", "attrs": {"href": "/about"}},
            ],
        },
        {
            "role": "main",
            "elements": [
                {"role": "heading", "text": "Example Domain", "attrs": {"level": 1}},
                {"role": "text", "text": "This domain is for use in illustrative examples."},
                {
                    "role": "link",
                    "text": "More information...",
                    "attrs": {"href": "https://www.iana.org/domains/example"},
                },
                {"role": "image", "attrs": {"src": "/logo.png", "alt": "Logo"}},
            ],
        },
        {
            "role": "table",
            "elements": [
                {"role": "row", "text": "A | B"},
            ],
        },
    ],
}

SAMPLE_SOM_JSON = json.dumps(SAMPLE_SOM)


# ---------------------------------------------------------------------------
# fetch() tests
# ---------------------------------------------------------------------------


class TestFetch:
    @patch("plasmate_scraper.fetch.subprocess.run")
    def test_successful_fetch(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0, stdout=SAMPLE_SOM_JSON, stderr=""
        )
        result = fetch("https://example.com")
        assert result["title"] == "Example Domain"
        assert result["url"] == "https://example.com"

    @patch("plasmate_scraper.fetch.subprocess.run")
    def test_nonzero_exit_raises(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=1, stdout="", stderr="network error"
        )
        with pytest.raises(PlasmateError) as exc_info:
            fetch("https://example.com")
        assert exc_info.value.returncode == 1

    @patch("plasmate_scraper.fetch.subprocess.run")
    def test_timeout_raises(self, mock_run):
        mock_run.side_effect = subprocess.TimeoutExpired(cmd="plasmate", timeout=30)
        with pytest.raises(PlasmateError, match="timed out"):
            fetch("https://example.com")

    @patch("plasmate_scraper.fetch.subprocess.run")
    def test_binary_not_found_raises(self, mock_run):
        mock_run.side_effect = FileNotFoundError()
        with pytest.raises(PlasmateBinaryNotFoundError):
            fetch("https://example.com")

    @patch("plasmate_scraper.fetch.subprocess.run")
    def test_text_format(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0, stdout="Hello world", stderr=""
        )
        result = fetch("https://example.com", format="text")
        assert result["text"] == "Hello world"
        assert result["url"] == "https://example.com"

        cmd = mock_run.call_args[0][0]
        assert "--format=text" in cmd

    @patch("plasmate_scraper.fetch.subprocess.run")
    def test_no_javascript(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0, stdout=SAMPLE_SOM_JSON, stderr=""
        )
        fetch("https://example.com", javascript=False)
        cmd = mock_run.call_args[0][0]
        assert "--no-js" in cmd

    @patch("plasmate_scraper.fetch.subprocess.run")
    def test_extra_args(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0, stdout=SAMPLE_SOM_JSON, stderr=""
        )
        fetch("https://example.com", extra_args=["--verbose"])
        cmd = mock_run.call_args[0][0]
        assert "--verbose" in cmd

    @patch("plasmate_scraper.fetch.subprocess.run")
    def test_custom_binary(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0, stdout=SAMPLE_SOM_JSON, stderr=""
        )
        fetch("https://example.com", binary="/usr/local/bin/plasmate")
        cmd = mock_run.call_args[0][0]
        assert cmd[0] == "/usr/local/bin/plasmate"


class TestFetchText:
    @patch("plasmate_scraper.fetch.subprocess.run")
    def test_returns_string(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0, stdout="Hello world", stderr=""
        )
        result = fetch_text("https://example.com")
        assert result == "Hello world"


# ---------------------------------------------------------------------------
# extract tests
# ---------------------------------------------------------------------------


class TestExtractText:
    def test_extracts_all_text(self):
        text = extract_text(SAMPLE_SOM)
        assert "Home" in text
        assert "Example Domain" in text
        assert "This domain is for use in illustrative examples." in text

    def test_empty_som(self):
        assert extract_text({}) == ""


class TestExtractLinks:
    def test_extracts_all_links(self):
        links = extract_links(SAMPLE_SOM)
        urls = [l["url"] for l in links]
        assert "/" in urls
        assert "/about" in urls
        assert "https://www.iana.org/domains/example" in urls

    def test_empty_som(self):
        assert extract_links({}) == []


class TestExtractHeadings:
    def test_extracts_headings(self):
        headings = extract_headings(SAMPLE_SOM)
        assert len(headings) == 1
        assert headings[0]["level"] == 1
        assert headings[0]["text"] == "Example Domain"

    def test_empty_som(self):
        assert extract_headings({}) == []


class TestExtractTables:
    def test_extracts_tables(self):
        tables = extract_tables(SAMPLE_SOM)
        assert len(tables) == 1

    def test_empty_som(self):
        assert extract_tables({}) == []


class TestExtractImages:
    def test_extracts_images(self):
        images = extract_images(SAMPLE_SOM)
        assert len(images) == 1
        assert images[0]["src"] == "/logo.png"

    def test_empty_som(self):
        assert extract_images({}) == []


class TestExtractByRole:
    def test_filter_by_role(self):
        links = extract_by_role(SAMPLE_SOM, "link")
        assert len(links) == 3

    def test_no_matches(self):
        assert extract_by_role(SAMPLE_SOM, "nonexistent") == []

    def test_empty_som(self):
        assert extract_by_role({}, "link") == []


# ---------------------------------------------------------------------------
# batch_fetch tests
# ---------------------------------------------------------------------------


class TestBatchFetch:
    @patch("plasmate_scraper.batch.subprocess.run")
    def test_batch_fetch_multiple(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0, stdout=SAMPLE_SOM_JSON, stderr=""
        )
        results = batch_fetch(
            ["https://a.com", "https://b.com"], max_concurrent=2
        )
        assert len(results) == 2
        assert all(r.get("title") == "Example Domain" for r in results)

    @patch("plasmate_scraper.batch.subprocess.run")
    def test_batch_fetch_preserves_order(self, mock_run):
        def side_effect(cmd, **kwargs):
            url = cmd[-1]
            som = {**SAMPLE_SOM, "url": url}
            return MagicMock(returncode=0, stdout=json.dumps(som), stderr="")

        mock_run.side_effect = side_effect
        urls = ["https://a.com", "https://b.com", "https://c.com"]
        results = batch_fetch(urls, max_concurrent=3)
        assert [r["url"] for r in results] == urls

    @patch("plasmate_scraper.batch.subprocess.run")
    def test_batch_fetch_error_handling(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=1, stdout="", stderr="fail"
        )
        results = batch_fetch(["https://a.com"], raise_on_error=False)
        assert len(results) == 1
        assert "error" in results[0]

    @patch("plasmate_scraper.batch.subprocess.run")
    def test_batch_fetch_raise_on_error(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=1, stdout="", stderr="fail"
        )
        with pytest.raises(PlasmateError):
            batch_fetch(["https://a.com"], raise_on_error=True)

    def test_batch_fetch_empty_list(self):
        results = batch_fetch([])
        assert results == []
