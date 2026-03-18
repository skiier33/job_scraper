"""Generate HTML dashboard with Chart.js visualizations."""

import json
from pathlib import Path
from typing import Optional

from config import DB_PATH, LOCATIONS, QUERY
from database.db import get_latest_counts, get_previous_counts, get_time_series


def generate_dashboard(
    db_path: Optional[Path] = None,
    output_path: Optional[Path] = None,
) -> Path:
    """Generate HTML dashboard with job count charts.

    Args:
        db_path: Path to SQLite database. Defaults to config DB_PATH.
        output_path: Path for output HTML file. Defaults to dashboard.html in project root.

    Returns:
        Path to generated dashboard file.
    """
    path = db_path or DB_PATH
    out = output_path or Path(__file__).parent.parent / "dashboard.html"

    time_series = get_time_series(path, locations=LOCATIONS)
    latest = dict(get_latest_counts(path, locations=LOCATIONS))
    previous = dict(get_previous_counts(path, locations=LOCATIONS))

    # Build datasets for line chart: {location: [(timestamp_str, count), ...]}
    by_location: dict[str, list[tuple[str, int]]] = {loc: [] for loc in LOCATIONS}
    for scraped_at, location, count in time_series:
        ts_str = scraped_at.strftime("%Y-%m-%d %H:%M")
        by_location[location].append((ts_str, count))

    # Sort each location's data by time
    for loc in by_location:
        by_location[loc].sort(key=lambda x: x[0])

    # Line chart: labels (unique timestamps) and datasets per location
    all_timestamps = sorted(set(ts for points in by_location.values() for ts, _ in points))
    line_datasets = []
    colors = {"Texas": "rgb(65, 105, 225)", "Colorado": "rgb(34, 139, 34)"}
    for loc in LOCATIONS:
        count_by_ts = dict(by_location[loc])
        counts = [count_by_ts.get(ts, None) for ts in all_timestamps]
        line_datasets.append({
            "label": loc,
            "data": counts,
            "borderColor": colors.get(loc, "rgb(128, 128, 128)"),
            "tension": 0.2,
        })

    # Bar chart data (use LOCATIONS order for consistency with line chart)
    bar_labels = [loc for loc in LOCATIONS if loc in latest]
    bar_data = [latest[loc] for loc in bar_labels]

    # Deltas
    deltas = []
    for loc in LOCATIONS:
        curr = latest.get(loc, 0)
        prev = previous.get(loc)
        if prev is not None:
            delta = curr - prev
            sign = "+" if delta >= 0 else ""
            deltas.append(f"{sign}{delta} {loc}")
        else:
            deltas.append(f"{loc}: {curr} (new)")

    html = _build_html(
        line_labels=all_timestamps,
        line_datasets=line_datasets,
        bar_labels=bar_labels,
        bar_data=bar_data,
        deltas=deltas,
        query=QUERY,
    )

    out.write_text(html, encoding="utf-8")
    return out


def _build_html(
    line_labels: list[str],
    line_datasets: list[dict],
    bar_labels: list[str],
    bar_data: list[int],
    deltas: list[str],
    query: str,
) -> str:
    """Build full HTML document with embedded Chart.js."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Petroleum Engineer Jobs - Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {{ font-family: system-ui, sans-serif; margin: 2rem; background: #1a1a2e; color: #eee; }}
        h1 {{ color: #e94560; }}
        h2 {{ color: #a2d2ff; margin-top: 2rem; }}
        .delta {{ font-size: 1.2rem; margin: 1rem 0; }}
        .delta span {{ margin-right: 1rem; padding: 0.25rem 0.5rem; border-radius: 4px; }}
        .delta-up {{ color: #4ade80; }}
        .delta-down {{ color: #f87171; }}
        .chart-container {{ position: relative; height: 300px; margin: 2rem 0; max-width: 900px; }}
    </style>
</head>
<body>
    <h1>Petroleum Engineer Jobs - Texas & Colorado</h1>
    <p>Query: <strong>{query}</strong></p>

    <h2>Change vs Previous Scrape</h2>
    <div class="delta">
        {_format_deltas(deltas)}
    </div>

    <h2>Job Count Over Time</h2>
    <div class="chart-container">
        <canvas id="lineChart"></canvas>
    </div>

    <h2>Latest Counts by Location</h2>
    <div class="chart-container">
        <canvas id="barChart"></canvas>
    </div>

    <script>
        const lineCtx = document.getElementById('lineChart').getContext('2d');
        new Chart(lineCtx, {{
            type: 'line',
            data: {{
                labels: {json.dumps(line_labels)},
                datasets: {json.dumps(line_datasets)}
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                scales: {{
                    y: {{ beginAtZero: true, grid: {{ color: '#333' }}, ticks: {{ color: '#aaa' }} }},
                    x: {{ grid: {{ color: '#333' }}, ticks: {{ color: '#aaa', maxRotation: 45 }} }}
                }},
                plugins: {{
                    legend: {{ labels: {{ color: '#eee' }} }}
                }}
            }}
        }});

        const barCtx = document.getElementById('barChart').getContext('2d');
        new Chart(barCtx, {{
            type: 'bar',
            data: {{
                labels: {json.dumps(bar_labels)},
                datasets: [{{
                    label: 'Job Count',
                    data: {json.dumps(bar_data)},
                    backgroundColor: ['rgba(65, 105, 225, 0.7)', 'rgba(34, 139, 34, 0.7)'],
                    borderColor: ['rgb(65, 105, 225)', 'rgb(34, 139, 34)'],
                    borderWidth: 1
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                scales: {{
                    y: {{ beginAtZero: true, grid: {{ color: '#333' }}, ticks: {{ color: '#aaa' }} }},
                    x: {{ grid: {{ color: '#333' }}, ticks: {{ color: '#aaa' }} }}
                }},
                plugins: {{
                    legend: {{ display: false }}
                }}
            }}
        }});
    </script>
</body>
</html>
"""


def _format_deltas(deltas: list[str]) -> str:
    """Format delta strings with appropriate CSS classes."""
    spans = []
    for d in deltas:
        if d.startswith("+") or "new" in d.lower():
            cls = "delta-up"
        elif d.startswith("-"):
            cls = "delta-down"
        else:
            cls = ""
        spans.append(f'<span class="{cls}">{d}</span>')
    return "\n        ".join(spans)
