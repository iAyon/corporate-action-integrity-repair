"""
Temporal Entity Alignment & Missing Merger/Rename Auditor.

Uses SEC EDGAR Submissions history ('formerNames' with from/to dates + filing spans)
and security trading date ranges (min_date..max_date from the Parquet price lake) to:
1. Validate whether candidate company links align BOTH by corporate name AND trading dates.
2. Recover true historical CIKs via historical SEC filings & formerNames (even for delisted/merged issuers).
3. Cross-check all existing CIK-linked securities in Intrinio's database against SEC formerNames
   to flag missing renames, stale names, name mismatches, and post-delisting/merger anomalies.
"""

import hashlib
import json
import re
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

import polars as pl
from psycopg2.extras import execute_values

from src.config import DATA_DIR, PARQUET_DIR
from src.detectors.candidate_resolver import match_company_names
from src.etl.db import get_db_connection, PG_SCHEMA
from src.research.sec_former_names import (
    load_or_build_sec_history,
    normalize_company_name,
)

AUDIT_SUMMARY_JSON = DATA_DIR / "output" / "sec_rename_merger_audit_summary.json"
AUDIT_DISCREPANCIES_CSV = DATA_DIR / "output" / "sec_rename_merger_discrepancies.csv"


def _parse_date(val: Optional[str]) -> Optional[date]:
    if not val:
        return None
    s = str(val).strip()[:10]
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return None


def date_ranges_overlap(
    start_a: Optional[str],
    end_a: Optional[str],
    start_b: Optional[str],
    end_b: Optional[str],
    buffer_days: int = 90,
) -> Tuple[bool, int, int]:
    """
    Evaluates whether security trading span [start_a, end_a] overlaps
    SEC entity/name interval [start_b, end_b] (with optional boundary buffer_days).

    Returns:
      (overlaps: bool, overlap_days: int, gap_days: int)
    """
    sa, ea = _parse_date(start_a), _parse_date(end_a)
    sb, eb = _parse_date(start_b), _parse_date(end_b)

    if sa is None or ea is None:
        # Without trading dates, cannot reject purely on dates
        return True, 0, 0

    if sb is None and eb is None:
        return True, (ea - sa).days + 1, 0

    eff_sb = (sb - timedelta(days=buffer_days)) if sb else date(1900, 1, 1)
    eff_eb = (eb + timedelta(days=buffer_days)) if eb else date(2099, 12, 31)

    latest_start = max(sa, eff_sb)
    earliest_end = min(ea, eff_eb)
    overlap_days = (earliest_end - latest_start).days + 1

    if overlap_days > 0:
        return True, overlap_days, 0

    gap_days = (latest_start - earliest_end).days
    return False, 0, gap_days


def verify_temporal_entity_match(
    security_name: str,
    sec_min_date: Optional[str],
    sec_max_date: Optional[str],
    intervals: List[Dict[str, Any]],
    meta_row: Optional[Dict[str, Any]] = None,
    name_threshold: float = 0.70,
    date_buffer_days: int = 180,
) -> Dict[str, Any]:
    """
    Evaluates whether a security's name and trading dates [sec_min_date, sec_max_date]
    align with a SEC CIK's name timeline ('formerNames' + current registered name)
    and SEC filing lifespan.
    """
    if not security_name or not intervals:
        return {
            "is_valid": False,
            "verdict": "no_sec_intervals",
            "name_similarity": 0.0,
            "date_overlaps": False,
            "gap_days": None,
            "matched_interval": None,
            "explanation": "Missing security name or SEC submission intervals.",
        }

    min_filing = meta_row.get("min_filing_date") if meta_row else intervals[0].get("min_filing_date")
    max_filing = meta_row.get("max_filing_date") if meta_row else intervals[0].get("max_filing_date")

    best_match = None
    best_name_only = None

    for iv in intervals:
        iv_name = iv.get("name") or ""
        sim, is_name_ok = match_company_names(security_name, iv_name)
        is_name_ok = is_name_ok and (sim >= name_threshold)

        iv_from = iv.get("from_date") or min_filing
        iv_to = iv.get("to_date")  # None means current active name

        iv_overlaps, ov_days, gap_days = date_ranges_overlap(
            sec_min_date, sec_max_date, iv_from, iv_to, buffer_days=date_buffer_days
        )

        # Also validate against the entity's overall filing lifespan when available
        life_overlaps, _, life_gap = date_ranges_overlap(
            sec_min_date, sec_max_date, min_filing, max_filing if not iv.get("is_current") else None,
            buffer_days=365,
        )

        candidate_info = {
            "interval": iv,
            "sim": sim,
            "is_name_ok": is_name_ok,
            "iv_overlaps": iv_overlaps,
            "life_overlaps": life_overlaps,
            "ov_days": ov_days,
            "gap_days": max(gap_days, life_gap if not life_overlaps else 0),
        }

        if best_name_only is None or sim > best_name_only["sim"]:
            best_name_only = candidate_info

        if is_name_ok and iv_overlaps and life_overlaps:
            score_key = (sim, 0 if not iv.get("is_current") else 1, ov_days)
            if best_match is None or score_key > best_match["_score_key"]:
                candidate_info["_score_key"] = score_key
                best_match = candidate_info

    if best_match is not None:
        iv = best_match["interval"]
        is_former = not iv.get("is_current", True)
        verdict = "temporal_former_name_match" if is_former else "temporal_current_name_match"
        window_str = f"[{iv.get('from_date') or 'start'} .. {iv.get('to_date') or 'present'}]"
        trade_str = f"[{sec_min_date or '?'} .. {sec_max_date or '?'}]"
        return {
            "is_valid": True,
            "verdict": verdict,
            "name_similarity": best_match["sim"],
            "date_overlaps": True,
            "overlap_days": best_match["ov_days"],
            "gap_days": 0,
            "matched_interval": iv,
            "explanation": (
                f"Matched SEC {'former name' if is_former else 'current name'} '{iv.get('name')}' "
                f"(similarity {best_match['sim']:.2f}); security trading span {trade_str} aligns with "
                f"SEC name window {window_str}."
            ),
        }

    # Check if name matched in a completely different era (date mismatch / ticker reuse)
    if best_name_only and best_name_only["is_name_ok"]:
        iv = best_name_only["interval"]
        return {
            "is_valid": False,
            "verdict": "temporal_date_mismatch",
            "name_similarity": best_name_only["sim"],
            "date_overlaps": False,
            "overlap_days": 0,
            "gap_days": best_name_only["gap_days"],
            "matched_interval": iv,
            "explanation": (
                f"Name '{security_name}' resembles SEC '{iv.get('name')}' (sim {best_name_only['sim']:.2f}), "
                f"but trading span [{sec_min_date}..{sec_max_date}] does not overlap SEC active/name dates "
                f"[{iv.get('from_date') or min_filing}..{iv.get('to_date') or max_filing}] (gap {best_name_only['gap_days']}d)."
            ),
        }

    best_iv = best_name_only["interval"] if best_name_only else intervals[-1]
    best_sim = best_name_only["sim"] if best_name_only else 0.0
    return {
        "is_valid": False,
        "verdict": "name_mismatch",
        "name_similarity": best_sim,
        "date_overlaps": best_name_only["iv_overlaps"] if best_name_only else False,
        "overlap_days": best_name_only["ov_days"] if best_name_only else 0,
        "gap_days": best_name_only["gap_days"] if best_name_only else None,
        "matched_interval": best_iv,
        "explanation": (
            f"Security '{security_name}' does not match SEC issuer '{best_iv.get('name')}' "
            f"or any of its former names (best similarity {best_sim:.2f})."
        ),
    }


def build_parquet_security_summary(parquet_dir: Path = PARQUET_DIR) -> pl.DataFrame:
    """
    Aggregates trading date ranges (min_date, max_date, n_days) and entity metadata
    per SECURITY_ID across all Parquet price files.
    """
    parts = []
    for p in sorted(Path(parquet_dir).glob("*.parquet")):
        try:
            part = (
                pl.scan_parquet(p)
                .group_by("SECURITY_ID")
                .agg([
                    pl.col("COMPANY_ID").drop_nulls().last().alias("COMPANY_ID"),
                    pl.col("CIK").drop_nulls().last().alias("CIK"),
                    pl.col("TICKER").drop_nulls().last().alias("TICKER"),
                    pl.col("NAME").drop_nulls().last().alias("NAME"),
                    pl.col("DATE").min().alias("min_date"),
                    pl.col("DATE").max().alias("max_date"),
                    pl.len().alias("n_days"),
                ])
                .collect()
            )
            parts.append(part)
        except Exception as e:
            print(f"[Warning] Reading summary from {p.name}: {e}")

    if not parts:
        return pl.DataFrame()

    combined = pl.concat(parts)
    # Collapse in case a SECURITY_ID spans multiple partitions
    summary = (
        combined.group_by("SECURITY_ID")
        .agg([
            pl.col("COMPANY_ID").drop_nulls().last().alias("COMPANY_ID"),
            pl.col("CIK").drop_nulls().last().alias("CIK"),
            pl.col("TICKER").drop_nulls().last().alias("TICKER"),
            pl.col("NAME").drop_nulls().last().alias("NAME"),
            pl.col("min_date").min().alias("min_date"),
            pl.col("max_date").max().alias("max_date"),
            pl.col("n_days").sum().alias("n_days"),
        ])
    )
    return summary


def build_temporal_lookup_indexes(
    meta_df: pl.DataFrame, names_df: pl.DataFrame
) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, List[Dict[str, Any]]], Dict[str, List[str]], Dict[str, List[str]]]:
    """
    Constructs fast in-memory lookup maps for temporal company matching:
    - meta_by_cik: cik -> metadata dict
    - intervals_by_cik: cik -> chronological list of name intervals
    - ticker_to_ciks: uppercase ticker -> list of matching CIKs
    - norm_name_to_ciks: normalized corporate name -> list of matching CIKs
    """
    meta_by_cik: Dict[str, Dict[str, Any]] = {}
    ticker_to_ciks: Dict[str, List[str]] = {}
    norm_name_to_ciks: Dict[str, List[str]] = {}
    intervals_by_cik: Dict[str, List[Dict[str, Any]]] = {}

    for r in meta_df.iter_rows(named=True):
        cik = r["cik"]
        meta_by_cik[cik] = r
        t_str = r.get("tickers") or ""
        if t_str:
            for t in t_str.split(","):
                t_up = t.strip().upper()
                if t_up:
                    ticker_to_ciks.setdefault(t_up, []).append(cik)

    for r in names_df.iter_rows(named=True):
        cik = r["cik"]
        intervals_by_cik.setdefault(cik, []).append(r)
        nm = r.get("normalized_name") or ""
        if nm:
            norm_name_to_ciks.setdefault(nm, []).append(cik)

    return meta_by_cik, intervals_by_cik, ticker_to_ciks, norm_name_to_ciks


def resolve_missing_company_temporally(
    security_name: str,
    ticker: Optional[str],
    sec_min_date: Optional[str],
    sec_max_date: Optional[str],
    meta_by_cik: Dict[str, Dict[str, Any]],
    intervals_by_cik: Dict[str, List[Dict[str, Any]]],
    ticker_to_ciks: Dict[str, List[str]],
    norm_name_to_ciks: Dict[str, List[str]],
) -> Dict[str, Any]:
    """
    Resolves a security missing a company link against the full SEC historical corpus
    using BOTH corporate name history ('formerNames') AND security trading dates.
    """
    candidate_ciks: List[str] = []
    seen = set()

    if ticker:
        for c in ticker_to_ciks.get(ticker.upper(), []):
            if c not in seen:
                seen.add(c)
                candidate_ciks.append(c)

    norm_sec_name = normalize_company_name(security_name)
    if norm_sec_name:
        for c in norm_name_to_ciks.get(norm_sec_name, []):
            if c not in seen:
                seen.add(c)
                candidate_ciks.append(c)

    best_valid = None
    best_rejected = None

    for cik in candidate_ciks:
        ivs = intervals_by_cik.get(cik, [])
        meta_row = meta_by_cik.get(cik)
        if not ivs:
            continue

        # Require strict threshold (0.90) if matched purely by name without ticker alignment
        sec_tickers = set((meta_row.get("tickers") or "").upper().split(",")) if meta_row else set()
        ticker_aligned = bool(ticker and ticker.upper() in sec_tickers)
        req_sim = 0.75 if ticker_aligned else 0.90

        res = verify_temporal_entity_match(
            security_name=security_name,
            sec_min_date=sec_min_date,
            sec_max_date=sec_max_date,
            intervals=ivs,
            meta_row=meta_row,
            name_threshold=req_sim,
        )
        res["cik"] = cik
        res["ticker_aligned"] = ticker_aligned
        res["sec_current_name"] = meta_row.get("current_name") if meta_row else None

        if res["is_valid"]:
            rank = (1 if ticker_aligned else 0, res["name_similarity"], res.get("overlap_days", 0))
            if best_valid is None or rank > best_valid["_rank"]:
                res["_rank"] = rank
                best_valid = res
        else:
            if best_rejected is None or res["name_similarity"] > best_rejected["name_similarity"]:
                best_rejected = res

    if best_valid is not None:
        return best_valid

    if best_rejected is not None:
        return best_rejected

    return {
        "is_valid": False,
        "verdict": "foreign_otc_unregistered",
        "cik": None,
        "name_similarity": 0.0,
        "date_overlaps": False,
        "explanation": f"No SEC EDGAR filing entity matching '{security_name}' ({ticker}); likely foreign unsponsored OTC.",
    }


def is_etf_or_trust_sponsor(db_name: Optional[str], sec_curr_name: Optional[str]) -> bool:
    """
    Identifies benign ETF / Exchange-Traded Fund / Series Trust mismatches where an
    individual fund share class trades under its parent Trust or asset-manager CIK
    (e.g., 'iShares ETF' filed under 'BlackRock Institutional Trust').
    Does NOT exempt operating corporations (e.g. 'Spacedev, Inc.') mistakenly linked to a trust CIK.
    """
    if not db_name or not sec_curr_name:
        return False
    db_re = r"\b(ETF|ETN|INDEX|FUND|FUNDS|TRUST|ISHARES|SPDR|VANGUARD|PROSHARES|INVESCO|WISDOMTREE|DIREXION|POWERSHARES|GLOBAL X|VANECK|DIMENSIONAL|SCHWAB|PIMCO)\b|\b(2X|3X)\b"
    sec_re = r"\b(TRUST|ETF|SERIES|FUNDS|FUND|BLACKROCK|INVESCO|VANGUARD|MANAGEMENT|ADVISORS|ADVISERS|INDEX|SHARES)\b"
    return bool(re.search(db_re, db_name, re.IGNORECASE) and re.search(sec_re, sec_curr_name, re.IGNORECASE))


def _ensure_audit_table_exists():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {PG_SCHEMA}.sec_rename_merger_audit (
            audit_id VARCHAR(64) PRIMARY KEY,
            security_id VARCHAR(32) NOT NULL,
            company_id VARCHAR(32),
            cik VARCHAR(10) NOT NULL,
            ticker VARCHAR(32),
            db_name TEXT,
            db_min_date DATE,
            db_max_date DATE,
            sec_current_name TEXT,
            sec_min_filing_date DATE,
            sec_max_filing_date DATE,
            former_names_json TEXT,
            audit_category VARCHAR(64) NOT NULL,
            name_similarity NUMERIC(6,3),
            explanation TEXT,
            source_url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_audit_cat ON {PG_SCHEMA}.sec_rename_merger_audit (audit_category);
        CREATE INDEX IF NOT EXISTS idx_audit_cik ON {PG_SCHEMA}.sec_rename_merger_audit (cik);
    """)
    conn.commit()
    cur.close()
    conn.close()


def audit_database_for_missing_renames_mergers(
    parquet_dir: Path = PARQUET_DIR,
    sync_postgres: bool = True,
) -> Dict[str, Any]:
    """
    Cross-checks all CIK-linked securities in Intrinio's Parquet lake against SEC EDGAR's
    'formerNames' and filing date spans to detect:
      1. missing_rename_stale_name: Intrinio DB still has a former name despite security trading past rename date.
      2. active_trading_during_sec_rename: SEC rename date fell inside the security's active trading span.
      3. cik_name_mismatch_possible_merger: Intrinio name matches neither SEC current name nor any former name.
      4. trading_after_sec_filings_ended: Security traded > 365 days past SEC max_filing_date (missed delisting/merger).
      5. verified_historical_former_name: Valid historical snapshot whose dates align with SEC formerName interval.
      6. verified_current_name: Clean alignment with current SEC entity name.
    """
    t0 = time.time()
    meta_df, names_df = load_or_build_sec_history()
    meta_by_cik, intervals_by_cik, _, _ = build_temporal_lookup_indexes(meta_df, names_df)

    print("[Audit Engine] Summarizing Parquet securities with CIK...")
    sec_summary = build_parquet_security_summary(parquet_dir)
    cik_secs = sec_summary.filter(pl.col("CIK").is_not_null() & (pl.col("CIK") != ""))
    print(f"[Audit Engine] Evaluating {len(cik_secs):,} CIK-linked securities against SEC formerNames...")

    counts: Dict[str, int] = {
        "missing_rename_stale_name": 0,
        "active_trading_during_sec_rename": 0,
        "cik_name_mismatch_possible_merger": 0,
        "trading_after_sec_filings_ended": 0,
        "verified_fund_trust_sponsor": 0,
        "verified_historical_former_name": 0,
        "verified_current_name": 0,
        "cik_not_in_sec_submissions": 0,
    }

    discrepancies: List[Dict[str, Any]] = []

    for row in cik_secs.iter_rows(named=True):
        raw_cik = str(row["CIK"]).strip().lstrip("0")
        if not raw_cik.isdigit():
            continue
        cik = raw_cik.zfill(10)
        sid = row["SECURITY_ID"]
        comp_id = row["COMPANY_ID"]
        ticker = row["TICKER"]
        db_name = (row["NAME"] or "").strip()
        min_d = row["min_date"]
        max_d = row["max_date"]

        meta_row = meta_by_cik.get(cik)
        ivs = intervals_by_cik.get(cik, [])
        if not meta_row or not ivs:
            counts["cik_not_in_sec_submissions"] += 1
            continue

        sec_curr_name = meta_row.get("current_name") or ""
        sec_min_f = meta_row.get("min_filing_date")
        sec_max_f = meta_row.get("max_filing_date")
        src_url = meta_row.get("source_url")

        # Evaluate similarity against current name and every formerName
        curr_sim, curr_ok = match_company_names(db_name, sec_curr_name)
        best_former = None
        rename_events_in_window = []

        for iv in ivs:
            if not iv.get("is_current"):
                f_sim, f_ok = match_company_names(db_name, iv.get("name") or "")
                if best_former is None or f_sim > best_former["sim"]:
                    best_former = {"interval": iv, "sim": f_sim, "ok": f_ok}

                to_dt = _parse_date(iv.get("to_date"))
                s_min = _parse_date(min_d)
                s_max = _parse_date(max_d)
                if to_dt and s_min and s_max and (s_min < to_dt < s_max):
                    rename_events_in_window.append(iv)

        # Check trading after SEC filings ended (> 365 days)
        s_max_dt = _parse_date(max_d)
        f_max_dt = _parse_date(sec_max_f)
        days_past_sec = (s_max_dt - f_max_dt).days if (s_max_dt and f_max_dt) else 0

        category = "verified_current_name"
        best_sim = curr_sim
        expl = ""

        # Priority 1: Intrinio DB still has a FORMER name even though trading continued past its to_date
        if best_former and best_former["ok"] and not curr_ok:
            iv = best_former["interval"]
            to_dt = _parse_date(iv.get("to_date"))
            if to_dt and s_max_dt and (s_max_dt - to_dt).days > 30:
                category = "missing_rename_stale_name"
                best_sim = best_former["sim"]
                expl = (
                    f"DB name '{db_name}' matches SEC formerName '{iv.get('name')}' (which ended {iv.get('to_date')}), "
                    f"but security traded through {max_d} under SEC current name '{sec_curr_name}'. Missing rename in DB."
                )
            else:
                category = "verified_historical_former_name"
                best_sim = best_former["sim"]
                expl = (
                    f"DB name '{db_name}' matches SEC formerName '{iv.get('name')}' ({iv.get('from_date')}..{iv.get('to_date')}); "
                    f"trading ended {max_d}."
                )
        # Priority 2: Intrinio name matches NEITHER current name NOR any formerNames
        elif not curr_ok and (best_former is None or not best_former["ok"]):
            best_sim = max(curr_sim, best_former["sim"] if best_former else 0.0)
            if is_etf_or_trust_sponsor(db_name, sec_curr_name):
                category = "verified_fund_trust_sponsor"
                expl = (
                    f"ETF/Fund security '{db_name}' registers under its trust/sponsor CIK '{sec_curr_name}'."
                )
            else:
                category = "cik_name_mismatch_possible_merger"
                former_list = [f"{iv.get('name')} ({iv.get('to_date')})" for iv in ivs if not iv.get("is_current")]
                expl = (
                    f"DB name '{db_name}' (traded {min_d}..{max_d}) matches neither SEC current name '{sec_curr_name}' "
                    f"nor formerNames {former_list[:3]} (max sim {best_sim:.2f}). Possible missed merger, spinoff, or mislinked CIK."
                )
        # Priority 3: Security traded > 365 days past SEC max filing date
        elif days_past_sec > 365:
            category = "trading_after_sec_filings_ended"
            expl = (
                f"Security traded through {max_d}, which is {days_past_sec} days after SEC CIK {cik} "
                f"last filed on {sec_max_f}. Check for missed merger/delisting or ticker reassignment."
            )
        # Priority 4: A corporate rename occurred in SEC formerNames during active trading
        elif rename_events_in_window:
            category = "active_trading_during_sec_rename"
            ev = rename_events_in_window[-1]
            expl = (
                f"SEC recorded rename from '{ev.get('name')}' on {ev.get('to_date')} -> '{sec_curr_name}' "
                f"while security traded ({min_d}..{max_d}). Verify rename/merger history in DB."
            )
        else:
            category = "verified_current_name"

        counts[category] += 1

        if category in {
            "missing_rename_stale_name",
            "active_trading_during_sec_rename",
            "cik_name_mismatch_possible_merger",
            "trading_after_sec_filings_ended",
        }:
            former_compact = [
                {"name": iv.get("name"), "from": iv.get("from_date"), "to": iv.get("to_date")}
                for iv in ivs if not iv.get("is_current")
            ]
            audit_id = "aud_" + hashlib.sha256(f"{sid}|{cik}|{category}".encode()).hexdigest()[:20]
            discrepancies.append({
                "audit_id": audit_id,
                "security_id": sid,
                "company_id": comp_id,
                "cik": cik,
                "ticker": ticker,
                "db_name": db_name,
                "db_min_date": min_d,
                "db_max_date": max_d,
                "sec_current_name": sec_curr_name,
                "sec_min_filing_date": sec_min_f,
                "sec_max_filing_date": sec_max_f,
                "former_names_json": json.dumps(former_compact),
                "audit_category": category,
                "name_similarity": round(float(best_sim), 3),
                "explanation": expl,
                "source_url": src_url,
            })

    # Write local summary and CSV report
    AUDIT_SUMMARY_JSON.parent.mkdir(parents=True, exist_ok=True)
    summary_payload = {
        "total_securities_evaluated": len(cik_secs),
        "elapsed_seconds": round(time.time() - t0, 2),
        "category_counts": counts,
        "total_discrepancies_flagged": len(discrepancies),
        "sample_discrepancies": discrepancies[:25],
    }
    with open(AUDIT_SUMMARY_JSON, "w", encoding="utf-8") as f:
        json.dump(summary_payload, f, indent=2)

    if discrepancies:
        pl.DataFrame(discrepancies).write_csv(AUDIT_DISCREPANCIES_CSV)

    if sync_postgres and discrepancies:
        _ensure_audit_table_exists()
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(f"TRUNCATE TABLE {PG_SCHEMA}.sec_rename_merger_audit;")
        dedup_map = {d["audit_id"]: d for d in discrepancies}
        tuples = [
            (
                d["audit_id"], d["security_id"], d["company_id"], d["cik"], d["ticker"],
                d["db_name"], d["db_min_date"] or None, d["db_max_date"] or None,
                d["sec_current_name"], d["sec_min_filing_date"] or None, d["sec_max_filing_date"] or None,
                d["former_names_json"], d["audit_category"], d["name_similarity"],
                d["explanation"], d["source_url"]
            )
            for d in dedup_map.values()
        ]
        execute_values(
            cur,
            f"""
            INSERT INTO {PG_SCHEMA}.sec_rename_merger_audit (
                audit_id, security_id, company_id, cik, ticker, db_name,
                db_min_date, db_max_date, sec_current_name, sec_min_filing_date,
                sec_max_filing_date, former_names_json, audit_category,
                name_similarity, explanation, source_url
            )
            VALUES %s
            ON CONFLICT (audit_id) DO UPDATE SET
                sec_current_name = EXCLUDED.sec_current_name,
                sec_max_filing_date = EXCLUDED.sec_max_filing_date,
                former_names_json = EXCLUDED.former_names_json,
                name_similarity = EXCLUDED.name_similarity,
                explanation = EXCLUDED.explanation;
            """,
            tuples,
            page_size=2000,
        )
        conn.commit()
        cur.close()
        conn.close()
        print(f"[Audit Engine] Synced {len(tuples):,} discrepancy records to {PG_SCHEMA}.sec_rename_merger_audit.")

    print("\n[Audit Engine] Cross-Check Results:")
    for k, v in counts.items():
        print(f"  - {k}: {v:,}")

    return summary_payload


if __name__ == "__main__":
    audit_database_for_missing_renames_mergers()
