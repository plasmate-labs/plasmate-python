"""Python toolkit for web scraping with Plasmate's Semantic Object Model."""

from plasmate_scraper.extract import (
    extract_by_role,
    extract_headings,
    extract_images,
    extract_links,
    extract_tables,
    extract_text,
)
from plasmate_scraper.fetch import fetch
from plasmate_scraper.batch import batch_fetch

__version__ = "0.1.0"

__all__ = [
    "fetch",
    "batch_fetch",
    "extract_text",
    "extract_links",
    "extract_headings",
    "extract_tables",
    "extract_images",
    "extract_by_role",
]
