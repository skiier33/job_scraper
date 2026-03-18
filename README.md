# Indeed Petroleum Engineer Job Scraper

Scrapes Indeed.com periodically for "petroleum engineer" job postings in Texas and Colorado, stores counts in SQLite, and generates a visual dashboard to track trends over time.

## Setup

1. Create and activate the virtual environment:

   ```bash
   python -m venv .venv
   .venv\Scripts\Activate.ps1   # Windows PowerShell
   # or: source .venv/bin/activate   # Linux/macOS
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. (Optional) For reliable scraping, set a ScrapeOps API key. Copy `.env.example` to `.env` and add your key:

   ```
   SCRAPEOPS_API_KEY=your_api_key_here
   ```

   Get a free key at [scrapeops.io](https://scrapeops.io/app/register/proxy/). Without it, direct scraping is used and may be blocked by Indeed.

## Usage

### Run once (for cron or Task Scheduler)

```bash
python main.py --once
```

### Run on schedule (every 6 hours by default)

```bash
python main.py
```

### Regenerate dashboard only (no scrape)

```bash
python main.py --viz-only
```

### Demo mode (seed sample data for testing dashboard)

```bash
python main.py --demo
```

### Custom database path

```bash
python main.py --once --db path/to/job_counts.db
```

## Output

- **Database:** `job_counts.db` in the project root (SQLite)
- **Dashboard:** `dashboard.html` in the project root

Open `dashboard.html` in a browser to view:

- Change vs previous scrape (delta)
- Line chart: job count over time per location
- Bar chart: latest counts by location

## Configuration

Edit `config.py` to change:

- `QUERY` — job search term (default: "petroleum engineer")
- `LOCATIONS` — list of locations (default: Texas, Colorado)
- `SCRAPE_INTERVAL_HOURS` — schedule interval (default: 6)
- `REQUEST_DELAY_SECONDS` — delay between requests (default: 4)
