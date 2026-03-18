"""Database module for job scraper."""

from database.db import (
    get_time_series,
    init_db,
    insert_job_count,
)

__all__ = ["init_db", "insert_job_count", "get_time_series"]
