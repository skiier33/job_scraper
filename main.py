"""Entry point for Indeed job scraper."""

import argparse
import logging
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv

from config import DB_PATH, LOCATIONS, QUERY, SCRAPE_INTERVAL_HOURS
from database.db import insert_job_count
from models import JobCountRecord
from database.db import init_db
from scraper.indeed import IndeedScraper
from viz.dashboard import generate_dashboard

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


def _seed_demo_data(db_path: Path) -> None:
    """Insert sample data for dashboard testing."""
    base = datetime.now(timezone.utc) - timedelta(days=7)
    for i in range(14):
        scraped_at = base + timedelta(hours=i * 12)
        for loc, base_count in [("Texas", 180), ("Colorado", 45)]:
            count = base_count + (i * 3) - (5 if loc == "Colorado" else 0)
            insert_job_count(db_path, JobCountRecord(
                scraped_at=scraped_at,
                location=loc,
                query=QUERY,
                job_count=max(10, count),
                total_results=max(10, count),
            ))


def run_scrape_and_viz(db_path: Path) -> None:
    """Run scraper and regenerate dashboard."""
    import os

    api_key = os.environ.get("SCRAPEOPS_API_KEY")
    scraper = IndeedScraper(api_key=api_key)
    scraper.run_scrape(query=QUERY, locations=LOCATIONS, db_path=db_path)
    out = generate_dashboard(db_path=db_path)
    logger.info(f"Dashboard written to {out}")


def main() -> None:
    """Parse args and run scraper once or on schedule."""
    parser = argparse.ArgumentParser(description="Scrape Indeed for petroleum engineer jobs")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run scrape once and exit (for cron/Task Scheduler)",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DB_PATH,
        help=f"Path to SQLite database (default: {DB_PATH})",
    )
    parser.add_argument(
        "--viz-only",
        action="store_true",
        help="Only regenerate dashboard from existing data",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Insert sample data and generate dashboard (for testing)",
    )
    args = parser.parse_args()

    init_db(args.db)

    if args.viz_only:
        generate_dashboard(db_path=args.db)
        logger.info("Dashboard regenerated")
        return

    if args.demo:
        _seed_demo_data(args.db)
        generate_dashboard(db_path=args.db)
        logger.info("Demo data seeded, dashboard written")
        return

    if args.once:
        run_scrape_and_viz(args.db)
        return

    # Scheduled mode
    from apscheduler.schedulers.blocking import BlockingScheduler
    from apscheduler.triggers.interval import IntervalTrigger

    run_scrape_and_viz(args.db)

    scheduler = BlockingScheduler()
    scheduler.add_job(
        lambda: run_scrape_and_viz(args.db),
        IntervalTrigger(hours=SCRAPE_INTERVAL_HOURS),
        id="indeed_scrape",
    )
    logger.info(f"Scheduler started: scraping every {SCRAPE_INTERVAL_HOURS} hours")
    scheduler.start()


if __name__ == "__main__":
    main()
