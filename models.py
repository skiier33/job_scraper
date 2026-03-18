"""Data models for job scraper."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class JobCountRecord:
    """Single job count record from a scrape."""

    scraped_at: datetime
    location: str
    query: str
    job_count: int
    total_results: Optional[int] = None
