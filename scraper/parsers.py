"""HTML parsers for Indeed job search results."""

import re
from typing import Optional

from bs4 import BeautifulSoup


def parse_job_count(html: str) -> Optional[int]:
    """Extract total job count from Indeed search results HTML.

    Indeed displays counts in various formats, e.g.:
    - "Page 1 of 234 jobs"
    - "234 jobs"
    - "1-10 of 234 jobs"

    Args:
        html: Raw HTML from Indeed job search page.

    Returns:
        Job count as integer, or None if not found.
    """
    soup = BeautifulSoup(html, "html.parser")

    # Try job count element (Indeed uses jobsearch-JobCountAndSortPane-jobCount)
    count_elem = soup.find(class_=re.compile(r"jobsearch-JobCountAndSortPane-jobCount|jobcount"))
    if count_elem and count_elem.get_text():
        match = re.search(r"[\d,]+", count_elem.get_text().replace(",", ""))
        if match:
            return int(match.group(0))

    # Try search results header text
    for elem in soup.find_all(string=re.compile(r"\d+.*job", re.I)):
        text = elem if isinstance(elem, str) else elem.get_text()
        match = re.search(r"(\d[\d,]*)\s*jobs?", text, re.I)
        if match:
            return int(match.group(1).replace(",", ""))

    # Fallback: regex over full page for "X jobs" or "of X jobs"
    patterns = [
        r"of\s+([\d,]+)\s+jobs",
        r"([\d,]+)\s+jobs?\s*(?:found|total)?",
        r"Page\s+\d+\s+of\s+([\d,]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, html, re.I)
        if match:
            return int(match.group(1).replace(",", ""))

    return None
