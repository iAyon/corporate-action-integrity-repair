# Corporate Action Integrity and Repair System
**Columbia University Capstone Project in Partnership with Intrinio**  
**Team Members:** Ayon (Team Lead / Data Engineer) & Yining (Analyst / QA)  
**Sponsor:** Matt / Intrinio  

An enterprise-grade automated data cleanup and ongoing monitoring system for US equities and OTC corporate actions. Ingests raw historical price feeds and benchmark anomaly sets, automatically discovers and verifies corporate action anomalies via primary regulatory filings (SEC EDGAR), generates standardized machine-readable proposed repairs, manages a human-in-the-loop analyst review dashboard on AWS RDS PostgreSQL, and executes automated dataset patching across a 20-file Parquet data lake.

---

## 🚀 Key System Capabilities & Metrics

| Component | Status | Metric / Output |
| :--- | :---: | :--- |
| **Benchmark Candidate Ingestion** | ✅ Production | **14,187 candidate records** ingested into Intrinio AWS RDS (`columbia.flagged_candidates`) |
| **Calibrated Candidate Resolver** | ✅ Production | **877** high-precision persistent splits proposed (filtered 75% noise via 20-day holding horizon), **3,993** historical CIK links recovered via `formerNames` & trading-date alignment, **252** ticker reuse collisions blocked, **9,273** verified no-change audits |
| **Temporal Entity & FormerNames Engine** | ✅ Production | Full SEC `formerNames` corpus (**995,055** CIKs / **1.06M** intervals cached; **16,539** relevant CIKs / **29,545** intervals synced to RDS) + trading-date alignment auditing **19,441** DB securities (**6,520** rename/merger discrepancies flagged in `columbia.sec_rename_merger_audit`) |
| **Automated Test Suite** | ✅ Passing | **23 / 23 unit tests passing (100% pass rate)** covering ETL, persistence, SEC `formerNames` timeline, temporal date alignment, and adjustment math |
| **Reference Benchmarks Solved** | ✅ Production | **6 / 6 reference benchmark scenarios** programmatically resolved (GIL, MARA, AAC/CART, TTF, ASFI, APTFF) |
| **Company Name Similarity Gate** | ✅ Production | Strict corporate name matching ($\ge 0.70$) preventing 76% ticker reuse errors (e.g. Carolina Trust Bank $\ne$ Instacart) |
| **Deep SEC Text Mining** | ✅ Production | Compliant SEC EDGAR crawler (10 req/s) mining verbatim excerpts from Form 8-K, 6-K, 10-Q |
| **M&A Conversion Ratio Engine** | ✅ Production | NLP extraction of cash consideration, stock exchange ratios, CVR milestones, and acquirer SEC CIKs/tickers |
| **Automated Lake Patching Engine** | ✅ Production | High-throughput Parquet lake patching with backward adjustment factors (`ADJ_FACTOR`, `ADJ_CLOSE`) and price continuity validation |
| **Audit & Metric Transparency** | ✅ Production | Clean separation of genuine dataset mutations from audited no-change validations in `columbia.applied_patches` |
| **Analyst Review Dashboard** | ✅ Production | Dual-mode Streamlit UI (AWS RDS Live + Offline) with 1-click SEC text mining and audit trails |

---

## 🎯 Project Goals & Coverage

The system systematically identifies, verifies, and repairs data quality issues in hierarchical order of priority:

1. **Missing splits and dividends:**
   - Detects unrecorded forward and reverse splits where price shifts sharply while `SPLIT_RATIO == 1.0`.
   - Distinguishes between genuine splits and massive cash distributions (e.g. Asta Funding's `$5.30` dividend on a `$9.80` stock).
   - Filters out non-split trading volume and meme-stock price spikes (e.g. ATA Creativity Global surge).
2. **Securities associated with the wrong company:**
   - Detects historical ticker reassignments and CIK collisions across time (e.g. 2012 `AAC` Australia Acquisition Corp vs. 2014 `AAC` AAC Holdings Inc.).
3. **Securities missing a parent company (`COMPANY_ID = NULL`):**
   - Automatically maps orphaned historical US securities to parent corporate CIKs via SEC EDGAR master directory.
   - Accurately classifies single-record unsponsored foreign pink sheets as `Foreign OTC (Unsponsored)` rather than orphaned US companies.
4. **Incorrect metadata post-merger/acquisition:**
   - Tracks completed acquisitions via SEC Form 8-K Item 2.01 and Form 25 (delisting notices) to flag terminal trading records and link surviving entities.
5. **Missing or incorrect stock-for-stock and cash conversion values:**
   - Automatically extracts cash per share, stock exchange ratios, and Contingent Value Rights (CVR) milestones from merger filings (e.g., ATVI $\rightarrow$ MSFT at `$95.00/sh` cash; CELG $\rightarrow$ BMY at `$50.00` cash + CVR).

---

## 🏗️ End-to-End System Architecture

```mermaid
flowchart TD
    subgraph Ingestion["1. Ingestion & Storage"]
        RawZips["20 Compressed CSV Zips (~15-20 GB)"] --> PolarsETL["Streaming Polars ETL"]
        PolarsETL --> ParquetLake[("Partitioned Parquet Lake (data/parquet/)")]
        ExcelBenchmark["Intrinio Benchmark (14,187 Cases)"] --> PG_Candidates[("AWS RDS: columbia.flagged_candidates")]
    end

    subgraph Detection["2. Multi-Tier Anomaly Engine & NLP"]
        ParquetLake --> AnomalyDetectors["Split, Dividend & Company Integrity Detectors"]
        PG_Candidates --> CandidateResolver["Candidate Resolver Engine"]
        AnomalyDetectors --> ProposedFixes[("AWS RDS: columbia.proposed_fixes")]
        CandidateResolver --> ProposedFixes
    end

    subgraph Research["3. Primary Regulatory Research & NLP"]
        ProposedFixes --> SECParser["Deep SEC Filing Parser (Form 8-K / 6-K / 10-Q)"]
        ProposedFixes --> MAExtractor["M&A Conversion Ratio Extractor (Item 2.01 & Form 25)"]
        SECParser --> SEC_EDGAR[("Official SEC EDGAR (10 req/s, Cached)")]
        MAExtractor --> SEC_EDGAR
        SECParser --> EnrichedFixes["Verbatim Excerpts & Accession URLs"]
        MAExtractor --> EnrichedFixes
        EnrichedFixes --> ProposedFixes
    end

    subgraph ReviewAndRepair["4. Review, Patching & Audit"]
        ProposedFixes --> StreamlitApp["Interactive Review Dashboard (Streamlit)"]
        StreamlitApp --> HumanReview{"Analyst Review\n(Approve / Reject)"}
        HumanReview --> ApprovedQueue["Status = 'approved'"]
        ApprovedQueue --> PatchEngine["Automated Parquet Lake Patching Engine"]
        PatchEngine --> PatchedLake[("Patched Parquet Lake (data/patched_parquet/)")]
        PatchEngine --> ContinuityCheck{"Split Continuity Check\n(Cliff Elimination)"}
        ContinuityCheck --> AuditLog[("AWS RDS: columbia.applied_patches")]
        PatchEngine --> StatusUpdate["Status = 'auto_applied'"]
        StatusUpdate --> ProposedFixes
    end
```

---

## 🎯 Reference Stress-Test Scenarios (Pressing Edge Cases Evaluated)

To stress-test the pipeline against real-world data integrity edge cases across splits, dividends, volatility spikes, ticker reuse, and unlinked OTC securities, we track how the system behaves on the following pressing benchmark scenarios (`data/output/benchmark_verdicts.json` generated directly from `columbia.proposed_fixes`):

### 1. `CART` / `AAC` — Ticker Reuse Collision (Goal 2 & 3 Stress Test)
* **Flagged Issue:** Recycled exchange tickers where a historical security (`Carolina Trust Bank` under `CART`, or 2012 *Australia Acquisition Corp* under `AAC`) collides with a later issuer holding the same symbol (*Maplebear Inc. / Instacart* under `CART`, or 2014 *AAC Holdings Inc.* under `AAC`).
* **Stress-Test Scenario:** *Can the matcher avoid linking historical securities to unrelated modern issuers that later reused the same ticker?*
* **Pipeline Output (`candidate_resolver`):** **Collision Blocked (`ticker_reuse_unlinked` / `temporal_date_mismatch`).** Using SEC `formerNames` (`from`/`to`), filing spans, and corporate name similarity (`0.07` for Carolina Trust vs Maplebear), the pipeline blocks **252** false ticker-reuse / wrong-era collisions (`action: no_action`, `status: verified_no_change`). *(Note: Case-specific 2012 `AAC` issuer re-association beyond `columbia.flagged_candidates` was verified separately by manual SEC inspection.)*

### 2. `AACG` — Market Volatility vs. Split (Goal 1 False Positive Stress Test)
* **Flagged Issue:** On February 4, 2021, `AACG` surged overnight (`$1.27 -> $19.50`, ratio `10.515`) while `SPLIT_RATIO = 1.0`.
* **Stress-Test Scenario:** *Does an extreme overnight non-split price jump trigger a false reverse stock split repair?*
* **Pipeline Output (`candidate_resolver`):** **No Split (`general_price_volatility`).** Filtered automatically (`action: no_action`, `status: verified_no_change`) because the move does not align with valid persistent split structures. On-demand SEC Form 6-K text mining in the dashboard additionally confirms non-split news volatility.

### 3. `TTF` — Closed-End Fund Capital Distribution (Goal 1 Stress Test)
* **Flagged Issue:** Large cash distributions relative to close price (`$2.81` / `30.1%` on `2015-01-16`; `$1.70` / `~15%` reference check).
* **Stress-Test Scenario:** *Are large closed-end fund capital distributions wrongly flagged as bad dividends or missing splits?*
* **Pipeline Output (`candidate_resolver`):** **Valid Fund Distribution (`valid_fund_capital_distribution`).** Classified with `action: no_action` and `status: verified_no_change` without mutating the record.

### 4. `ASFI` — Special Dividend Masquerading as Split (Goal 1 False Positive Stress Test)
* **Flagged Issue:** On March 1, 2018, Asta Funding dropped ~50% overnight (`$9.80 -> $4.85`) on the ex-date of a `$5.30` cash dividend.
* **Stress-Test Scenario:** *Does the detector distinguish a massive special cash dividend from a 2-for-1 split?*
* **Pipeline Output (`candidate_resolver`):** **Valid Special Dividend (`explained_by_special_dividend` / `valid_special_return_of_capital`).** Both dividend and split rules verify `P_{t-1} - Div ≈ P_t` and emit `action: no_action` (`status: verified_no_change`), preventing a false 2:1 split insertion. SEC Form 8-K (`0001437749-18-001713`) confirms the `$5.30` cash distribution.

### 5. `REX` — Historical Security Missing Company Link (Goal 3 Stress Test)
* **Flagged Issue:** `sec_gNwKW9` has historical price records spanning `1987-11-05 .. 2017-11-21` with `COMPANY_ID = NULL`.
* **Stress-Test Scenario:** *Can the temporal SEC entity resolver accurately link a long-delisted historical issuer without touching modern tickers?*
* **Pipeline Output (`candidate_resolver`):** **Linked via Historical SEC Entity (`temporal_current_name_match`).** Matched against the full SEC submissions corpus to *Virexx Medical Corp* (`CIK: 0001275011`, similarity `1.00`, `action: create`, `status: approved`).

### 6. `APTFF` — Single-Record Unsponsored Foreign OTC (Goal 3 Stress Test)
* **Flagged Issue:** `sec_zJEG86` (*AP (Thailand) Public Company Limited*) contains 1 price record (`2026-03-04`) with `COMPANY_ID` missing.
* **Stress-Test Scenario:** *Does the pipeline avoid inventing bogus US company links for single-record unsponsored foreign OTC quotes?*
* **Pipeline Output (`candidate_resolver`):** **Preserved Unlinked (`foreign_otc_unregistered`).** Found zero US SEC reporting entities matching AP Thailand (`action: no_action`, `status: verified_no_change`).

### 7. `GIL` & `MARA` — Persistence & Oscillation Boundary Checks (Post-Feedback Calibration)
* **`MARA` (2012 sub-$1 tick noise):** Alternating `$0.51 <-> $1.00` ticks filtered out cleanly as `penny_stock_tick_noise` / `oscillating_bid_ask_noise` (`status: verified_no_change`).
* **`GIL` (2007-05-25 price drop `$68.45 -> $34.54`):** Held at `~$35` over the 20-day horizon; suppressed automatically (`split_already_recorded_nearby`) because the Parquet partition contains an inverted `SPLIT_RATIO = 0.5` row shifted by 1 trading day (`2007-05-29` post-holiday)—confirming the ±5-day nearby-action check flags shifted/misrecorded splits for review.

---

## 📋 Standardized Proposed Fix Specification

All proposed fixes are machine-readable, consistent, and adhere to the project JSON schema stored in `columbia.proposed_fixes`:

```json
{
  "fix_id": "fix_9e8436ca210cc947",
  "case_id": "case_10283",
  "ticker": "AVEO",
  "security_id": "sec_0XLjqy",
  "company_id": "com_z59amz",
  "cik": "0001325879",
  "date": "2013-05-02",
  "type": "split",
  "field": "SPLIT_RATIO",
  "current_value": "1.0",
  "value": "2.0",
  "action": "create",
  "confidence": 0.98,
  "verdict": "missing_2_for_1_split",
  "source": "sec_8k",
  "source_id": "0001325879-13-000021",
  "source_url": "https://www.sec.gov/Archives/edgar/data/1325879/000132587913000021/form8k.htm",
  "explanation": "Identified 2:1 forward split via overnight price movement: close dropped from $5.26 to $2.65 (ratio: 0.5038). SEC Form 8-K confirms 2:1 split payable on May 2, 2013.",
  "status": "approved"
}
```

---

## 📁 Repository Structure

```text
├── .env.example                  # Template for AWS RDS PostgreSQL & SEC User-Agent credentials
├── .gitignore                    # Excludes raw data zips, parquet files, and local SEC caches
├── requirements.txt              # Production dependencies (polars, psycopg2, streamlit, bs4)
├── README.md                     # Comprehensive project documentation
├── dashboard/
│   └── app.py                    # Multi-tab Streamlit Analyst Review UI (AWS RDS Live + Local)
├── src/
│   ├── config.py                 # Central configuration, split thresholds, and paths
│   ├── pipeline.py               # Orchestration pipeline
│   ├── detectors/
│   │   ├── base.py                 # Abstract BaseDetector interface
│   │   ├── candidate_resolver.py   # Automated resolution of all 14,187 benchmark cases
│   │   ├── rename_merger_auditor.py # Trading-date entity matcher & missing rename/merger DB cross-checker
│   │   ├── split_detector.py       # Forward/reverse missing split detector
│   │   ├── dividend_detector.py    # Dividend anomaly & extreme yield detector
│   │   └── company_detector.py     # Missing company & CIK collision detector
│   ├── etl/
│   │   ├── db.py                   # PostgreSQL connection manager & schema initializer
│   │   ├── inspect_db.py           # DB connection & privilege verification tool
│   │   ├── load_candidates_to_pg.py # Bulk loader for Excel benchmark records to RDS
│   │   ├── convert_to_parquet.py   # Streaming Polars CSV-to-Parquet data lake converter
│   │   └── apply_patches.py        # Automated dataset patching engine & price continuity validator
│   ├── models/
│   │   └── schemas.py              # Pydantic data schemas for alerts and proposed fixes
│   └── research/
│       ├── sec_client.py           # SEC EDGAR REST API client (10 req/s rate-limiting + formerNames)
│       ├── sec_former_names.py     # Bulk & API harvester storing SEC CIK formerNames + dates in Parquet/RDS
│       ├── filing_parser.py        # Deep SEC filing text parser & verbatim excerpt miner
│       └── ma_extractor.py         # M&A conversion ratio & delisting terms extractor
└── tests/
    ├── test_split_detector.py      # Unit tests for split detection algorithms
    ├── test_ma_extractor.py        # Unit tests for M&A terms and CVR extraction
    ├── test_apply_patches.py       # Unit tests for backward adjustments & split continuity
    ├── test_feedback_calibrations.py # Unit tests for sponsor calibration filters
    └── test_sec_former_names_and_temporal.py # Unit tests for SEC formerNames & trading-date alignment
```

---

## ⚡ Quickstart & Execution Guide

### 1. Setup Environment
```powershell
# Clone the repository
git clone https://github.com/intrinio/columbia-corporate-actions.git
cd columbia-corporate-actions

# Install dependencies
pip install -r requirements.txt

# Configure .env with your AWS RDS and SEC User-Agent credentials
cp .env.example .env
```

### 2. Run Automated Unit Tests (100% Pass Rate)
```powershell
python -m unittest discover tests
```

### 3. Ingest Flagged Benchmark Cases to AWS RDS
```powershell
python -m src.etl.load_candidates_to_pg
```

### 4. Run Automated Candidate Resolver Across All 14k Cases
```powershell
python -m src.detectors.candidate_resolver
```

### 5. Execute Automated Dataset Patching & Lake Export
```powershell
# Dry-run preview
python -m src.etl.apply_patches --dry-run

# Live patch execution across AWS RDS and 20 Parquet lake files
python -m src.etl.apply_patches --apply --patch-parquet
```

### 6. Launch Interactive Analyst Review Dashboard
```powershell
streamlit run dashboard/app.py
```
* Access live at: **`http://localhost:8501`**

---

## 🔐 Compliance & Governance
- **SEC EDGAR Compliance:** Fully adheres to SEC EDGAR’s Fair Access Policy (10 requests/second maximum enforced via token-bucket throttling with custom declared `User-Agent` headers). Local caching in `data/sec_cache/` prevents duplicate network roundtrips.
- **Data Licensing:** Exclusively primary public regulatory filings (SEC EDGAR Form 8-K, 6-K, 10-Q, 25-NSE) and issuer investor relations announcements are utilized for authoritative verification.
- **Auditability:** Every patch applied to the dataset generates an immutable, timestamped audit log in `columbia.applied_patches` recording the reviewer identity, original value, repaired value, and backward continuity metrics.
