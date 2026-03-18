"""SQLite database for job count storage."""

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

from models import JobCountRecord


def init_db(db_path: Path) -> None:
    """Create database and job_counts table if they do not exist.

    Args:
        db_path: Path to SQLite database file.
    """
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS job_counts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scraped_at TIMESTAMP NOT NULL,
            location TEXT NOT NULL,
            query TEXT NOT NULL,
            job_count INTEGER NOT NULL,
            total_results INTEGER
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_job_counts_scraped_location "
        "ON job_counts(scraped_at, location)"
    )
    conn.commit()
    conn.close()


def insert_job_count(db_path: Path, record: JobCountRecord) -> None:
    """Insert a job count record.

    Args:
        db_path: Path to SQLite database file.
        record: JobCountRecord to insert.
    """
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        INSERT INTO job_counts (scraped_at, location, query, job_count, total_results)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            record.scraped_at.isoformat(),
            record.location,
            record.query,
            record.job_count,
            record.total_results,
        ),
    )
    conn.commit()
    conn.close()


def get_time_series(
    db_path: Path,
    locations: Optional[List[str]] = None,
) -> List[Tuple[datetime, str, int]]:
    """Get job counts over time for visualization.

    Args:
        db_path: Path to SQLite database file.
        locations: Optional list of locations to filter. If None, returns all.

    Returns:
        List of (scraped_at, location, job_count) tuples ordered by scraped_at.
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    if locations:
        placeholders = ",".join("?" * len(locations))
        cursor.execute(
            f"""
            SELECT scraped_at, location, job_count
            FROM job_counts
            WHERE location IN ({placeholders})
            ORDER BY scraped_at ASC
            """,
            locations,
        )
    else:
        cursor.execute(
            """
            SELECT scraped_at, location, job_count
            FROM job_counts
            ORDER BY scraped_at ASC
            """
        )

    rows = cursor.fetchall()
    conn.close()

    result: List[Tuple[datetime, str, int]] = []
    for row in rows:
        scraped_at = datetime.fromisoformat(row["scraped_at"])
        result.append((scraped_at, row["location"], row["job_count"]))

    return result


def get_latest_counts(
    db_path: Path,
    locations: Optional[List[str]] = None,
) -> List[Tuple[str, int]]:
    """Get the most recent job count per location.

    Args:
        db_path: Path to SQLite database file.
        locations: Optional list of locations to filter. If None, returns all.

    Returns:
        List of (location, job_count) tuples.
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    if locations:
        placeholders = ",".join("?" * len(locations))
        cursor.execute(
            f"""
            SELECT location, job_count
            FROM job_counts j1
            WHERE location IN ({placeholders})
            AND scraped_at = (
                SELECT MAX(scraped_at) FROM job_counts j2
                WHERE j2.location = j1.location
            )
            ORDER BY location
            """,
            locations,
        )
    else:
        cursor.execute(
            """
            SELECT location, job_count
            FROM job_counts j1
            WHERE scraped_at = (
                SELECT MAX(scraped_at) FROM job_counts j2
                WHERE j2.location = j1.location
            )
            ORDER BY location
            """
        )

    rows = cursor.fetchall()
    conn.close()

    return [(row["location"], row["job_count"]) for row in rows]


def get_previous_counts(
    db_path: Path,
    locations: Optional[List[str]] = None,
) -> List[Tuple[str, int]]:
    """Get the second-most-recent job count per location (for delta calculation).

    Args:
        db_path: Path to SQLite database file.
        locations: Optional list of locations to filter. If None, returns all.

    Returns:
        List of (location, job_count) tuples.
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    if locations:
        placeholders = ",".join("?" * len(locations))
        cursor.execute(
            f"""
            WITH ranked AS (
                SELECT location, job_count,
                    ROW_NUMBER() OVER (PARTITION BY location ORDER BY scraped_at DESC) as rn
                FROM job_counts
                WHERE location IN ({placeholders})
            )
            SELECT location, job_count
            FROM ranked
            WHERE rn = 2
            ORDER BY location
            """,
            locations,
        )
    else:
        cursor.execute(
            """
            WITH ranked AS (
                SELECT location, job_count,
                    ROW_NUMBER() OVER (PARTITION BY location ORDER BY scraped_at DESC) as rn
                FROM job_counts
            )
            SELECT location, job_count
            FROM ranked
            WHERE rn = 2
            ORDER BY location
            """
        )

    rows = cursor.fetchall()
    conn.close()

    return [(row["location"], row["job_count"]) for row in rows]
