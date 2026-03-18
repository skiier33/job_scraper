"""Configuration for Indeed job scraper."""

from pathlib import Path

# Search configuration
QUERY = "petroleum engineer"
LOCATIONS = ["Texas", "Colorado"]

# Scheduling
SCRAPE_INTERVAL_HOURS = 6

# Database
DB_PATH = Path(__file__).parent / "job_counts.db"

# Scraper settings
REQUEST_DELAY_SECONDS = 4
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
