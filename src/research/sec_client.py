"""
Authoritative SEC EDGAR Client for corporate action verification.
Complies with SEC fair-access policy:
- Enforces max 10 requests per second.
- Custom User-Agent header (format: Sample Company Name AdminContact@<sample company domain>.com).
- Caching layer to avoid duplicate downloads.
"""

import json
import time
import zipfile
from pathlib import Path
import requests
from typing import Dict, Any, Optional, List
from src.config import SEC_USER_AGENT, DATA_DIR


SUBMISSIONS_CACHE_DIR = DATA_DIR / "sec_cache" / "submissions"
BULK_SUBMISSIONS_ZIP = DATA_DIR / "sec_cache" / "submissions.zip"


def normalize_sec_date(date_str: Optional[str]) -> Optional[str]:
    """Converts SEC ISO timestamps like '2021-10-27T04:00:00.000Z' to 'YYYY-MM-DD'."""
    if not date_str:
        return None
    s = str(date_str).strip()
    if len(s) >= 10 and s[4] == "-" and s[7] == "-":
        return s[:10]
    return s


def extract_former_names_timeline(sub: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Extracts chronological name history intervals (formerNames + current registered name)
    from a SEC EDGAR submissions JSON payload (e.g. CIK0001326801.json).
    """
    if not sub:
        return []

    cik = str(sub.get("cik", "")).strip().lstrip("0").zfill(10)
    current_name = (sub.get("name") or "").strip()
    tickers = [t.upper() for t in (sub.get("tickers") or []) if t]
    exchanges = [e for e in (sub.get("exchanges") or []) if e]

    recent = sub.get("filings", {}).get("recent", {})
    archive_files = sub.get("filings", {}).get("files", []) or []
    filing_dates = [d for d in (recent.get("filingDate") or []) if d]
    for af in archive_files:
        if af.get("filingFrom"):
            filing_dates.append(normalize_sec_date(af["filingFrom"]))
        if af.get("filingTo"):
            filing_dates.append(normalize_sec_date(af["filingTo"]))
    filing_dates = [d for d in filing_dates if d]
    min_filing_date = min(filing_dates) if filing_dates else None
    max_filing_date = max(filing_dates) if filing_dates else None

    former_raw = sub.get("formerNames") or []
    intervals: List[Dict[str, Any]] = []

    parsed_former = []
    for entry in former_raw:
        fname = (entry.get("name") or "").strip()
        f_from = normalize_sec_date(entry.get("from"))
        f_to = normalize_sec_date(entry.get("to"))
        if fname:
            parsed_former.append((f_from or "", f_to or "", fname))

    # Sort former names chronologically by (from, to)
    parsed_former.sort(key=lambda x: (x[0], x[1]))

    for f_from, f_to, fname in parsed_former:
        intervals.append({
            "cik": cik,
            "name": fname,
            "from_date": f_from or None,
            "to_date": f_to or None,
            "is_current": False,
            "tickers": tickers,
            "exchanges": exchanges,
            "min_filing_date": min_filing_date,
            "max_filing_date": max_filing_date,
        })

    # Add current registered name interval starting after the last former name's to_date
    if current_name:
        last_to = None
        for _, f_to, _ in parsed_former:
            if f_to and (last_to is None or f_to > last_to):
                last_to = f_to
        current_from = last_to or min_filing_date
        intervals.append({
            "cik": cik,
            "name": current_name,
            "from_date": current_from,
            "to_date": None,  # Active current name
            "is_current": True,
            "tickers": tickers,
            "exchanges": exchanges,
            "min_filing_date": min_filing_date,
            "max_filing_date": max_filing_date,
        })

    return intervals


class SECEdgarClient:
    """Client for querying SEC EDGAR company directory and filing metadata."""

    BASE_URL = "https://data.sec.gov"
    DIRECTORY_URL = "https://www.sec.gov/files/company_tickers.json"

    def __init__(self, user_agent: str = SEC_USER_AGENT):
        self.user_agent = user_agent
        self.headers = {
            "User-Agent": self.user_agent,
            "Accept-Encoding": "gzip, deflate",
            "Host": "data.sec.gov"
        }
        self.last_request_time = 0.0
        self._ticker_cik_cache: Optional[Dict[str, Dict[str, Any]]] = None
        SUBMISSIONS_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    def _rate_limit(self):
        """Enforce maximum 10 requests per second (0.1s minimum delay between requests)."""
        elapsed = time.time() - self.last_request_time
        if elapsed < 0.12:
            time.sleep(0.12 - elapsed)
        self.last_request_time = time.time()

    def get_company_tickers_directory(self) -> Dict[str, Dict[str, Any]]:
        """
        Retrieves the official SEC mapping of Ticker -> CIK, Title.
        Returns a dict keyed by uppercase ticker.
        """
        if self._ticker_cik_cache is not None:
            return self._ticker_cik_cache

        self._rate_limit()
        headers = dict(self.headers)
        headers["Host"] = "www.sec.gov"
        response = requests.get(self.DIRECTORY_URL, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()

        # Format: {"0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."}, ...}
        mapping = {}
        for entry in data.values():
            ticker = entry["ticker"].upper()
            mapping[ticker] = {
                "cik": str(entry["cik_str"]).zfill(10),
                "title": entry["title"],
                "ticker": ticker
            }
        self._ticker_cik_cache = mapping
        return mapping

    def get_company_submissions(self, cik: str, use_cache: bool = True) -> Optional[Dict[str, Any]]:
        """
        Retrieves recent filing metadata and formerNames for a given CIK from SEC EDGAR
        (or local submissions cache / bulk archive when available).
        """
        clean_cik = str(cik).strip().lstrip("0")
        if not clean_cik or not clean_cik.isdigit():
            return None
        clean_cik = clean_cik.zfill(10)
        cache_path = SUBMISSIONS_CACHE_DIR / f"CIK{clean_cik}.json"

        if use_cache and cache_path.exists():
            try:
                return json.loads(cache_path.read_text(encoding="utf-8"))
            except Exception:
                pass

        url = f"{self.BASE_URL}/submissions/CIK{clean_cik}.json"
        self._rate_limit()
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            if response.status_code == 404:
                return None
            response.raise_for_status()
            data = response.json()
            if use_cache:
                try:
                    cache_path.write_text(json.dumps(data), encoding="utf-8")
                except Exception:
                    pass
            return data
        except requests.RequestException as e:
            print(f"[SEC Client Warning] Failed to fetch submissions for CIK {clean_cik}: {e}")
            return None

    def get_former_names(self, cik: str, use_cache: bool = True) -> List[Dict[str, Any]]:
        """
        Returns chronological formerNames and current registered name intervals
        for a given CIK from SEC submissions JSON.
        """
        sub = self.get_company_submissions(cik, use_cache=use_cache)
        if not sub:
            return []
        return extract_former_names_timeline(sub)

    def find_filings_for_date_range(
        self, cik: str, start_date: str, end_date: str, form_types: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Finds filings (e.g. 8-K, 10-Q, 6-K) for a company between start_date and end_date.
        """
        sub = self.get_company_submissions(cik)
        if not sub or "filings" not in sub or "recent" not in sub["filings"]:
            return []

        recent = sub["filings"]["recent"]
        results = []
        n_filings = len(recent.get("accessionNumber", []))

        for i in range(n_filings):
            filing_date = recent["filingDate"][i]
            form = recent["form"][i]
            
            if start_date <= filing_date <= end_date:
                if form_types is None or form in form_types:
                    acc_num = recent["accessionNumber"][i].replace("-", "")
                    doc_name = recent["primaryDocument"][i]
                    cik_num = str(cik).lstrip("0")
                    filing_url = f"https://www.sec.gov/Archives/edgar/data/{cik_num}/{acc_num}/{doc_name}"
                    
                    results.append({
                        "form": form,
                        "filing_date": filing_date,
                        "report_date": recent["reportDate"][i],
                        "accession_number": recent["accessionNumber"][i],
                        "primary_doc": doc_name,
                        "url": filing_url,
                        "items": recent.get("items", [""])[i] if "items" in recent else ""
                    })

        return results
