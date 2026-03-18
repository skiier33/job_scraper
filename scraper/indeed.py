"""Indeed.com job scraper."""

import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Union
from urllib.parse import urlencode

import requests

from config import (
    DB_PATH,
    LOCATIONS,
    QUERY,
    REQUEST_DELAY_SECONDS,
    USER_AGENT,
)
from database.db import init_db, insert_job_count
from models import JobCountRecord
from scraper.parsers import parse_job_count

logger = logging.getLogger(__name__)


class IndeedScraper:
    """Scrapes Indeed for job counts by query and location."""

    BASE_URL = "https://www.indeed.com/jobs"
    SCRAPEOPS_URL = "https://proxy.scrapeops.io/v1/structured-data/indeed/job-search"

    def __init__(
        self,
        api_key: Optional[str] = None,
        delay_seconds: int = REQUEST_DELAY_SECONDS,
        user_agent: str = USER_AGENT,
    ) -> None:
        """Initialize scraper.

        Args:
            api_key: Optional ScrapeOps API key. If set, uses API instead of direct scrape.
            delay_seconds: Delay between requests in seconds.
            user_agent: User-Agent header for requests.
        """
        self.api_key = api_key
        self.delay_seconds = delay_seconds
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": user_agent})

    def scrape_location(self, query: str, location: str) -> Optional[int]:
        """Scrape job count for a single query/location.

        Args:
            query: Job search query.
            location: Geographic location.

        Returns:
            Job count if successful, None otherwise.
        """
        if self.api_key:
            count = self._scrape_via_api(query, location)
        else:
            count = self._scrape_direct(query, location)

        if self.delay_seconds > 0:
            time.sleep(self.delay_seconds)

        return count

    def _scrape_via_api(self, query: str, location: str) -> Optional[int]:
        """Scrape using ScrapeOps API."""
        params = {
            "api_key": self.api_key,
            "query": query,
            "location": location,
            "country": "us",
        }
        url = f"{self.SCRAPEOPS_URL}?{urlencode(params)}"
        try:
            resp = self.session.get(url, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            jobs = data.get("jobs", [])
            total = data.get("total_results")
            if total is not None:
                return int(total)
            return len(jobs) if jobs else 0
        except (requests.RequestException, ValueError, KeyError) as e:
            logger.warning(f"ScrapeOps API failed for {location}: {e}")
            return None

    def _scrape_direct(self, query: str, location: str) -> Optional[int]:
        """Scrape directly from Indeed (may be blocked)."""
        params = {"q": query, "l": location}
        url = f"{self.BASE_URL}?{urlencode(params)}"
        try:
            resp = self.session.get(url, timeout=30)
            resp.raise_for_status()
            count = parse_job_count(resp.text)
            if count is not None:
                return count
            logger.warning(f"Could not parse job count from Indeed for {location}")
            return None
        except requests.RequestException as e:
            logger.warning(f"Direct scrape failed for {location}: {e}")
            return None

    def run_scrape(
        self,
        query: str = QUERY,
        locations: List[str] = LOCATIONS,
        db_path: Optional[Union[str, Path]] = None,
    ) -> None:
        """Run full scrape for all locations and persist to database.

        Args:
            query: Job search query.
            locations: List of locations to scrape.
            db_path: Path to SQLite DB. Defaults to config DB_PATH.
        """
        path = Path(db_path) if db_path else DB_PATH
        init_db(path)

        scraped_at = datetime.now(timezone.utc)

        for location in locations:
            count = self.scrape_location(query, location)
            if count is not None:
                record = JobCountRecord(
                    scraped_at=scraped_at,
                    location=location,
                    query=query,
                    job_count=count,
                    total_results=count,
                )
                insert_job_count(path, record)
                logger.info(f"Stored {count} jobs for {location}")
            else:
                logger.warning(f"Skipped {location}: could not get count")
