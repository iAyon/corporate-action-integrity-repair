"""
SEC EDGAR Former Names & Submissions Timeline Harvester.

Harvests historical entity names, effective date ranges ('formerNames' from/to),
tickers, and filing date spans from SEC EDGAR Submissions JSON:
  https://data.sec.gov/submissions/CIK{cik10}.json
(and SEC bulk submissions.zip when available locally).

Enables:
1. Temporal trading-date-aligned company matching (eliminating ticker-reuse errors
   while recovering true historical CIKs via formerNames like 'Facebook Inc' -> META).
2. Database cross-check auditing to discover missing mergers, corporate renames,
   and stale CIK/name records across Intrinio's security master & price lake.
"""

import hashlib
import json
import re
import time
import zipfile
from pathlib import Path
from typing import Dict, Any, List, Optional, Set, Tuple

import polars as pl
from psycopg2.extras import execute_values

from src.config import DATA_DIR, PARQUET_DIR
from src.etl.db import get_db_connection, PG_SCHEMA
from src.research.sec_client import (
    SECEdgarClient,
    BULK_SUBMISSIONS_ZIP,
    extract_former_names_timeline,
)

SEC_CACHE_DIR = DATA_DIR / "sec_cache"
SEC_METADATA_PARQUET = SEC_CACHE_DIR / "sec_cik_metadata.parquet"
SEC_FORMER_NAMES_PARQUET = SEC_CACHE_DIR / "sec_former_names.parquet"


def normalize_company_name(name: Optional[str]) -> str:
    """Normalizes corporate names for indexing and structural comparison."""
    if not name:
        return ""
    n = name.upper()
    n = re.sub(r"\s*/\s*[A-Z]{2,4}/?\s*$", "", n)
    n = re.sub(r"[^A-Z0-9\s]", " ", n)
    n = re.sub(r"\bS\s+A\s*(?:B\s*)?(?:DE\s*C\s*V)?\b", " ", n)
    n = re.sub(r"\bC\s+V\b", " ", n)
    n = re.sub(
        r"\b(INCORPORATED|INC|CORPORATION|CORP|COMPANY|CO|HOLDINGS|HOLDING|"
        r"LLC|LIMITED|LTD|PLC|SAB|SA|DE|CV|NV|AG|SE|AB|ASA|OYJ|SP|ADR)\b",
        " ",
        n,
    )
    return " ".join(n.split())


def _make_history_id(cik: str, name: str, from_date: Optional[str], to_date: Optional[str], is_current: bool) -> str:
    raw = f"{cik}|{name}|{from_date or ''}|{to_date or ''}|{int(is_current)}"
    return "hist_" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def parse_submission_record(sub: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Parses a single SEC EDGAR submissions JSON object (e.g. CIK0001326801.json)
    into (metadata_row, former_names_rows).
    """
    if not sub:
        return None, []

    raw_cik = str(sub.get("cik", "")).strip().lstrip("0")
    if not raw_cik or not raw_cik.isdigit():
        return None, []
    cik = raw_cik.zfill(10)

    current_name = (sub.get("name") or "").strip()
    tickers = [t.strip().upper() for t in (sub.get("tickers") or []) if t and str(t).strip()]
    exchanges = [e.strip() for e in (sub.get("exchanges") or []) if e and str(e).strip()]

    recent = sub.get("filings", {}).get("recent", {})
    archive_files = sub.get("filings", {}).get("files", []) or []
    filing_dates = [d for d in (recent.get("filingDate") or []) if d]
    filing_count = len(filing_dates)
    for af in archive_files:
        filing_count += int(af.get("filingCount") or 0)
        if af.get("filingFrom"):
            filing_dates.append(str(af["filingFrom"])[:10])
        if af.get("filingTo"):
            filing_dates.append(str(af["filingTo"])[:10])
    filing_dates = [d for d in filing_dates if d]
    min_filing_date = min(filing_dates) if filing_dates else None
    max_filing_date = max(filing_dates) if filing_dates else None

    source_url = f"https://data.sec.gov/submissions/CIK{cik}.json"
    intervals = extract_former_names_timeline(sub)
    former_count = sum(1 for item in intervals if not item["is_current"])

    meta_row = {
        "cik": cik,
        "current_name": current_name,
        "normalized_name": normalize_company_name(current_name),
        "tickers": ",".join(dict.fromkeys(tickers)),
        "exchanges": ",".join(dict.fromkeys(exchanges)),
        "entity_type": (sub.get("entityType") or "")[:64] or None,
        "sic": str(sub.get("sic") or "")[:16] or None,
        "sic_description": sub.get("sicDescription") or None,
        "state_of_incorporation": (sub.get("stateOfIncorporation") or "")[:16] or None,
        "min_filing_date": min_filing_date,
        "max_filing_date": max_filing_date,
        "filing_count": filing_count,
        "former_names_count": former_count,
        "source_url": source_url,
    }

    name_rows: List[Dict[str, Any]] = []
    tickers_str = meta_row["tickers"]
    for item in intervals:
        nm = item["name"]
        name_rows.append({
            "history_id": _make_history_id(cik, nm, item["from_date"], item["to_date"], item["is_current"]),
            "cik": cik,
            "name": nm,
            "normalized_name": normalize_company_name(nm),
            "from_date": item["from_date"],
            "to_date": item["to_date"],
            "is_current": bool(item["is_current"]),
            "tickers": tickers_str,
            "min_filing_date": item["min_filing_date"],
            "max_filing_date": item["max_filing_date"],
            "source_url": source_url,
        })

    return meta_row, name_rows


def harvest_from_bulk_zip(
    zip_path: Path = BULK_SUBMISSIONS_ZIP,
    target_ciks: Optional[Set[str]] = None,
    save_parquet: bool = True,
) -> Tuple[pl.DataFrame, pl.DataFrame]:
    """
    Streams SEC bulk submissions.zip and extracts metadata + formerNames timelines
    for every CIK (or a target subset). Saves fast local Parquet caches.
    """
    if not Path(zip_path).exists():
        raise FileNotFoundError(f"SEC bulk submissions zip not found at {zip_path}")

    norm_targets: Optional[Set[str]] = None
    if target_ciks is not None:
        norm_targets = {str(c).strip().lstrip("0").zfill(10) for c in target_ciks if str(c).strip().lstrip("0").isdigit()}

    meta_records: List[Dict[str, Any]] = []
    name_records: List[Dict[str, Any]] = []

    t0 = time.time()
    main_pattern = re.compile(r"^(?:.*/)?CIK(\d{10})\.json$", re.IGNORECASE)
    scanned = 0

    print(f"[SEC Former Names] Scanning bulk archive: {zip_path}...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            m = main_pattern.match(info.filename)
            if not m:
                continue  # Skip -submissions-XXX.json overflow pages
            cik = m.group(1)
            if norm_targets is not None and cik not in norm_targets:
                continue

            scanned += 1
            try:
                raw_bytes = zf.read(info.filename)
                sub = json.loads(raw_bytes.decode("utf-8", errors="ignore"))
                meta_row, n_rows = parse_submission_record(sub)
                if meta_row:
                    meta_records.append(meta_row)
                    name_records.extend(n_rows)
            except Exception as e:
                if scanned <= 10:
                    print(f"[SEC Former Names Warning] Failed parsing {info.filename}: {e}")

            if scanned % 100000 == 0:
                print(f"  ...parsed {scanned:,} CIK files ({len(name_records):,} name intervals) in {time.time() - t0:.1f}s")

    meta_schema = {
        "cik": pl.String,
        "current_name": pl.String,
        "normalized_name": pl.String,
        "tickers": pl.String,
        "exchanges": pl.String,
        "entity_type": pl.String,
        "sic": pl.String,
        "sic_description": pl.String,
        "state_of_incorporation": pl.String,
        "min_filing_date": pl.String,
        "max_filing_date": pl.String,
        "filing_count": pl.Int64,
        "former_names_count": pl.Int64,
        "source_url": pl.String,
    }
    names_schema = {
        "history_id": pl.String,
        "cik": pl.String,
        "name": pl.String,
        "normalized_name": pl.String,
        "from_date": pl.String,
        "to_date": pl.String,
        "is_current": pl.Boolean,
        "tickers": pl.String,
        "min_filing_date": pl.String,
        "max_filing_date": pl.String,
        "source_url": pl.String,
    }

    meta_df = pl.DataFrame(meta_records, schema=meta_schema) if meta_records else pl.DataFrame(schema=meta_schema)
    names_df = pl.DataFrame(name_records, schema=names_schema) if name_records else pl.DataFrame(schema=names_schema)

    print(
        f"[SEC Former Names] Parsed {len(meta_df):,} CIK entities and "
        f"{len(names_df):,} historical/current name intervals in {time.time() - t0:.1f}s."
    )

    if save_parquet and target_ciks is None:
        SEC_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        meta_df.write_parquet(SEC_METADATA_PARQUET)
        names_df.write_parquet(SEC_FORMER_NAMES_PARQUET)
        print(f"[SEC Former Names] Saved Parquet caches to {SEC_CACHE_DIR}")

    return meta_df, names_df


def fetch_ciks_via_api(
    ciks: List[str],
    client: Optional[SECEdgarClient] = None,
    use_cache: bool = True,
) -> Tuple[pl.DataFrame, pl.DataFrame]:
    """
    Hits https://data.sec.gov/submissions/CIK{cik10}.json for every provided CIK
    (respecting SEC 10 req/sec fair-access rate limit) and extracts formerNames + dates.
    """
    sec_client = client or SECEdgarClient()
    clean_ciks = sorted({
        str(c).strip().lstrip("0").zfill(10)
        for c in ciks
        if c and str(c).strip().lstrip("0").isdigit()
    })

    meta_records: List[Dict[str, Any]] = []
    name_records: List[Dict[str, Any]] = []

    print(f"[SEC API Harvester] Fetching submissions for {len(clean_ciks):,} CIKs...")
    t0 = time.time()
    for idx, cik in enumerate(clean_ciks, 1):
        sub = sec_client.get_company_submissions(cik, use_cache=use_cache)
        if sub:
            meta_row, n_rows = parse_submission_record(sub)
            if meta_row:
                meta_records.append(meta_row)
                name_records.extend(n_rows)
        if idx % 250 == 0:
            print(f"  ...processed {idx:,}/{len(clean_ciks):,} CIKs ({time.time() - t0:.1f}s)")

    meta_df = pl.DataFrame(meta_records) if meta_records else pl.DataFrame()
    names_df = pl.DataFrame(name_records) if name_records else pl.DataFrame()
    return meta_df, names_df


def collect_database_ciks(parquet_dir: Path = PARQUET_DIR) -> Set[str]:
    """Collects all unique non-null CIKs across the Parquet price lake and AWS RDS flagged_candidates."""
    ciks: Set[str] = set()
    for p in sorted(Path(parquet_dir).glob("*.parquet")):
        try:
            vals = (
                pl.scan_parquet(p)
                .select(pl.col("CIK").drop_nulls().unique())
                .collect()["CIK"]
                .to_list()
            )
            for v in vals:
                s = str(v).strip().lstrip("0")
                if s.isdigit():
                    ciks.add(s.zfill(10))
        except Exception as e:
            print(f"[Warning] Reading CIKs from {p.name}: {e}")

    try:
        conn = get_db_connection()
        cur = conn.cursor()
        for tbl in ("flagged_candidates", "proposed_fixes"):
            cur.execute(f"SELECT DISTINCT cik FROM {PG_SCHEMA}.{tbl} WHERE cik IS NOT NULL;")
            for (v,) in cur.fetchall():
                s = str(v).strip().lstrip("0")
                if s.isdigit():
                    ciks.add(s.zfill(10))
        cur.close()
        conn.close()
    except Exception as e:
        print(f"[Warning] Could not fetch RDS CIKs: {e}")

    return ciks


def ensure_sec_tables_exist():
    """Creates columbia.sec_cik_metadata and columbia.sec_cik_former_names in AWS RDS PostgreSQL."""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {PG_SCHEMA}.sec_cik_metadata (
            cik VARCHAR(10) PRIMARY KEY,
            current_name TEXT,
            normalized_name TEXT,
            tickers TEXT,
            exchanges TEXT,
            entity_type VARCHAR(64),
            sic VARCHAR(16),
            sic_description TEXT,
            state_of_incorporation VARCHAR(16),
            min_filing_date DATE,
            max_filing_date DATE,
            filing_count INTEGER,
            former_names_count INTEGER,
            source_url TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS {PG_SCHEMA}.sec_cik_former_names (
            history_id VARCHAR(64) PRIMARY KEY,
            cik VARCHAR(10) NOT NULL,
            name TEXT NOT NULL,
            normalized_name TEXT,
            from_date DATE,
            to_date DATE,
            is_current BOOLEAN NOT NULL DEFAULT FALSE,
            tickers TEXT,
            min_filing_date DATE,
            max_filing_date DATE,
            source_url TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_sec_fn_cik ON {PG_SCHEMA}.sec_cik_former_names (cik);
        CREATE INDEX IF NOT EXISTS idx_sec_fn_norm ON {PG_SCHEMA}.sec_cik_former_names (normalized_name);
        CREATE INDEX IF NOT EXISTS idx_sec_meta_norm ON {PG_SCHEMA}.sec_cik_metadata (normalized_name);
    """)
    conn.commit()
    cur.close()
    conn.close()


def sync_sec_history_to_postgres(
    meta_df: pl.DataFrame,
    names_df: pl.DataFrame,
    target_ciks: Optional[Set[str]] = None,
    include_public_ticker_ciks: bool = True,
) -> Tuple[int, int]:
    """
    Stores harvested CIK metadata & formerNames date intervals into AWS RDS PostgreSQL.
    To keep RDS responsive, stores all database/target CIKs + all SEC entities that
    have public tickers or former names matching our universe.
    """
    ensure_sec_tables_exist()

    if target_ciks is not None:
        keep_ciks = set(target_ciks)
        if include_public_ticker_ciks and "tickers" in meta_df.columns:
            pub_ciks = meta_df.filter(pl.col("tickers").is_not_null() & (pl.col("tickers") != ""))["cik"].to_list()
            keep_ciks.update(pub_ciks)
        meta_sub = meta_df.filter(pl.col("cik").is_in(list(keep_ciks))).unique(subset=["cik"], keep="last")
        names_sub = names_df.filter(pl.col("cik").is_in(list(keep_ciks))).unique(subset=["history_id"], keep="last")
    else:
        meta_sub = meta_df.unique(subset=["cik"], keep="last")
        names_sub = names_df.unique(subset=["history_id"], keep="last")

    conn = get_db_connection()
    cur = conn.cursor()

    meta_tuples = [
        (
            r["cik"], r["current_name"], r["normalized_name"], r["tickers"], r["exchanges"],
            r["entity_type"], r["sic"], r["sic_description"], r["state_of_incorporation"],
            r["min_filing_date"] or None, r["max_filing_date"] or None,
            int(r["filing_count"] or 0), int(r["former_names_count"] or 0), r["source_url"]
        )
        for r in meta_sub.iter_rows(named=True)
    ]

    if meta_tuples:
        execute_values(
            cur,
            f"""
            INSERT INTO {PG_SCHEMA}.sec_cik_metadata (
                cik, current_name, normalized_name, tickers, exchanges, entity_type,
                sic, sic_description, state_of_incorporation, min_filing_date,
                max_filing_date, filing_count, former_names_count, source_url
            )
            VALUES %s
            ON CONFLICT (cik) DO UPDATE SET
                current_name = EXCLUDED.current_name,
                normalized_name = EXCLUDED.normalized_name,
                tickers = EXCLUDED.tickers,
                exchanges = EXCLUDED.exchanges,
                min_filing_date = EXCLUDED.min_filing_date,
                max_filing_date = EXCLUDED.max_filing_date,
                filing_count = EXCLUDED.filing_count,
                former_names_count = EXCLUDED.former_names_count,
                updated_at = CURRENT_TIMESTAMP;
            """,
            meta_tuples,
            page_size=2000,
        )

    name_tuples = [
        (
            r["history_id"], r["cik"], r["name"], r["normalized_name"],
            r["from_date"] or None, r["to_date"] or None, bool(r["is_current"]),
            r["tickers"], r["min_filing_date"] or None, r["max_filing_date"] or None,
            r["source_url"]
        )
        for r in names_sub.iter_rows(named=True)
    ]

    if name_tuples:
        execute_values(
            cur,
            f"""
            INSERT INTO {PG_SCHEMA}.sec_cik_former_names (
                history_id, cik, name, normalized_name, from_date, to_date,
                is_current, tickers, min_filing_date, max_filing_date, source_url
            )
            VALUES %s
            ON CONFLICT (history_id) DO UPDATE SET
                from_date = EXCLUDED.from_date,
                to_date = EXCLUDED.to_date,
                is_current = EXCLUDED.is_current,
                tickers = EXCLUDED.tickers,
                min_filing_date = EXCLUDED.min_filing_date,
                max_filing_date = EXCLUDED.max_filing_date;
            """,
            name_tuples,
            page_size=2000,
        )

    conn.commit()
    cur.close()
    conn.close()
    print(f"[Postgres Sync] Stored {len(meta_tuples):,} CIK metadata rows and {len(name_tuples):,} former/current name intervals in {PG_SCHEMA}.")
    return len(meta_tuples), len(name_tuples)


def load_or_build_sec_history(force_rebuild: bool = False) -> Tuple[pl.DataFrame, pl.DataFrame]:
    """Loads cached SEC formerNames Parquet tables, or builds them from submissions.zip."""
    if not force_rebuild and SEC_METADATA_PARQUET.exists() and SEC_FORMER_NAMES_PARQUET.exists():
        return pl.read_parquet(SEC_METADATA_PARQUET), pl.read_parquet(SEC_FORMER_NAMES_PARQUET)
    if BULK_SUBMISSIONS_ZIP.exists():
        return harvest_from_bulk_zip(BULK_SUBMISSIONS_ZIP, save_parquet=True)
    raise FileNotFoundError(
        f"Neither cached Parquet files ({SEC_FORMER_NAMES_PARQUET}) nor {BULK_SUBMISSIONS_ZIP} exist."
    )


if __name__ == "__main__":
    meta_df, names_df = load_or_build_sec_history()
    db_ciks = collect_database_ciks()
    print(f"Collected {len(db_ciks):,} unique CIKs from Intrinio Parquet lake + RDS.")
    sync_sec_history_to_postgres(meta_df, names_df, target_ciks=db_ciks, include_public_ticker_ciks=True)
