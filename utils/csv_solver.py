# utils/csv_solver.py
# --------------------------------------------------
# Deterministic CSV solver for IITM TDS Project 2
# --------------------------------------------------

import csv
import json
from io import StringIO
from datetime import datetime
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import requests
import re


# -----------------------------
# CSV SOURCE EXTRACTION
# -----------------------------
def _extract_csv_source(html: str, base_url: str) -> tuple[str, str]:
    """
    Returns:
        ("url", csv_url)
        ("inline", csv_text)
        ("table", table_html)
    """
    soup = BeautifulSoup(html, "html.parser")

    # 1. CSV download link
    link = soup.find("a", href=lambda x: x and x.lower().endswith(".csv"))
    if link:
        return ("url", urljoin(base_url, link["href"]))

    # 2. Inline CSV in <pre>
    for pre in soup.find_all("pre"):
        text = pre.get_text().strip()
        if "," in text and "\n" in text:
            return ("inline", text)

    # 3. HTML table
    table = soup.find("table")
    if table:
        return ("table", str(table))

    raise ValueError("CSV source not found")


# -----------------------------
# CSV LOADING
# -----------------------------
def _load_rows(source: tuple[str, str]) -> list[dict]:
    kind, data = source

    if kind == "url":
        resp = requests.get(data, timeout=20)
        resp.raise_for_status()
        csv_text = resp.text

    elif kind == "inline":
        csv_text = data

    elif kind == "table":
        soup = BeautifulSoup(data, "html.parser")
        rows = []
        headers = []

        for i, tr in enumerate(soup.find_all("tr")):
            cells = [c.get_text(strip=True) for c in tr.find_all(["th", "td"])]
            if i == 0:
                headers = cells
            else:
                if len(cells) == len(headers):
                    rows.append(dict(zip(headers, cells)))
        return rows

    else:
        raise ValueError("Unknown CSV source")

    reader = csv.DictReader(StringIO(csv_text))
    return [dict(row) for row in reader]


# -----------------------------
# VALUE NORMALIZATION
# -----------------------------
def _normalize_value(value: str):
    if value is None:
        return None

    v = value.strip()

    # Integer
    if re.fullmatch(r"-?\d+", v):
        return int(v)

    # Float
    if re.fullmatch(r"-?\d+\.\d+", v):
        return float(v)

    # ISO or common date formats
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(v, fmt).date().isoformat()
        except Exception:
            pass

    return v


# -----------------------------
# MAIN SOLVER
# -----------------------------
def solve_csv_task(html: str, base_url: str) -> str:
    """
    Extract CSV from HTML and return canonical normalized JSON string.
    """

    source = _extract_csv_source(html, base_url)
    rows = _load_rows(source)

    # Normalize values
    normalized_rows = []
    for row in rows:
        norm = {k: _normalize_value(v) for k, v in row.items()}
        normalized_rows.append(norm)

    # Canonical key ordering
    normalized_rows = [
        dict(sorted(row.items(), key=lambda kv: kv[0]))
        for row in normalized_rows
    ]

    # Canonical row ordering
    normalized_rows.sort(
        key=lambda r: tuple("" if v is None else str(v) for v in r.values())
    )

    return json.dumps(
        normalized_rows,
        ensure_ascii=False,
        separators=(",", ":"),
    )
