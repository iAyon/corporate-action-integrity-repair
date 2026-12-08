"""
Unit tests for SEC Submissions formerNames extraction, temporal trading-date matching,
and database missing-rename / merger cross-check auditing.
"""

import unittest
from src.research.sec_client import extract_former_names_timeline
from src.research.sec_former_names import parse_submission_record
from src.detectors.rename_merger_auditor import (
    date_ranges_overlap,
    verify_temporal_entity_match,
    resolve_missing_company_temporally,
    is_etf_or_trust_sponsor,
)


META_SAMPLE_JSON = {
    "cik": "0001326801",
    "entityType": "operating",
    "sic": "7370",
    "sicDescription": "Services-Computer Programming, Data Processing, Etc.",
    "stateOfIncorporation": "DE",
    "name": "Meta Platforms, Inc.",
    "tickers": ["META", "METAM"],
    "exchanges": ["Nasdaq"],
    "formerNames": [
        {
            "name": "Facebook Inc",
            "from": "2005-05-06T04:00:00.000Z",
            "to": "2021-10-27T04:00:00.000Z",
        }
    ],
    "filings": {
        "recent": {
            "filingDate": ["2026-11-30", "2024-07-16"],
            "form": ["4", "10-Q"],
            "accessionNumber": ["0001-26-001", "0001-24-002"],
            "primaryDocument": ["doc1.xml", "doc2.htm"],
            "reportDate": ["2026-11-28", "2024-06-30"],
        },
        "files": [
            {
                "name": "CIK0001326801-submissions-001.json",
                "filingCount": 2001,
                "filingFrom": "2017-08-17",
                "filingTo": "2024-07-14",
            },
            {
                "name": "CIK0001326801-submissions-002.json",
                "filingCount": 1259,
                "filingFrom": "2005-05-06",
                "filingTo": "2017-08-15",
            },
        ],
    },
}


class TestSECFormerNamesAndTemporalMatching(unittest.TestCase):

    def test_parse_meta_former_names_and_archive_lifespan(self):
        meta, intervals = parse_submission_record(META_SAMPLE_JSON)
        self.assertEqual(meta["cik"], "0001326801")
        self.assertEqual(meta["current_name"], "Meta Platforms, Inc.")
        self.assertEqual(meta["min_filing_date"], "2005-05-06")
        self.assertEqual(meta["max_filing_date"], "2026-11-30")
        self.assertEqual(meta["filing_count"], 3262)
        self.assertEqual(meta["former_names_count"], 1)

        self.assertEqual(len(intervals), 2)
        former, current = intervals[0], intervals[1]
        self.assertFalse(former["is_current"])
        self.assertEqual(former["name"], "Facebook Inc")
        self.assertEqual(former["from_date"], "2005-05-06")
        self.assertEqual(former["to_date"], "2021-10-27")

        self.assertTrue(current["is_current"])
        self.assertEqual(current["name"], "Meta Platforms, Inc.")
        self.assertEqual(current["from_date"], "2021-10-27")
        self.assertIsNone(current["to_date"])

    def test_date_ranges_overlap(self):
        overlaps, ov_days, gap = date_ranges_overlap(
            "2012-05-18", "2021-10-27", "2005-05-06", "2021-10-27", buffer_days=0
        )
        self.assertTrue(overlaps)
        self.assertGreater(ov_days, 3000)
        self.assertEqual(gap, 0)

        # Separated by years
        overlaps2, _, gap2 = date_ranges_overlap(
            "2006-01-01", "2008-06-01", "2022-01-01", "2026-01-01", buffer_days=180
        )
        self.assertFalse(overlaps2)
        self.assertGreater(gap2, 4000)

    def test_temporal_match_resolves_facebook_former_name_to_meta(self):
        meta, intervals = parse_submission_record(META_SAMPLE_JSON)
        res = verify_temporal_entity_match(
            security_name="Facebook Inc",
            sec_min_date="2012-05-18",
            sec_max_date="2021-10-01",
            intervals=intervals,
            meta_row=meta,
        )
        self.assertTrue(res["is_valid"])
        self.assertEqual(res["verdict"], "temporal_former_name_match")
        self.assertGreaterEqual(res["name_similarity"], 0.99)
        self.assertTrue(res["date_overlaps"])

    def test_temporal_match_rejects_same_name_wrong_era(self):
        # Entity existed only 2022-2026, but historical security traded 2006-2008
        modern_only_meta = {
            "cik": "0009999999",
            "current_name": "ACME CORP",
            "tickers": "ACME",
            "min_filing_date": "2022-06-01",
            "max_filing_date": "2026-10-01",
        }
        modern_only_ivs = [
            {
                "cik": "0009999999",
                "name": "ACME CORP",
                "from_date": "2022-06-01",
                "to_date": None,
                "is_current": True,
                "min_filing_date": "2022-06-01",
                "max_filing_date": "2026-10-01",
            }
        ]
        res = verify_temporal_entity_match(
            security_name="Acme Corp",
            sec_min_date="2006-01-01",
            sec_max_date="2008-05-01",
            intervals=modern_only_ivs,
            meta_row=modern_only_meta,
        )
        self.assertFalse(res["is_valid"])
        self.assertEqual(res["verdict"], "temporal_date_mismatch")

    def test_resolve_missing_company_temporally_blocks_ticker_reuse(self):
        cart_meta = {
            "cik": "0001579091",
            "current_name": "MAPLEBEAR INC",
            "tickers": "CART",
            "min_filing_date": "2023-08-25",
            "max_filing_date": "2026-11-30",
        }
        cart_ivs = extract_former_names_timeline({
            "cik": "0001579091",
            "name": "MAPLEBEAR INC",
            "tickers": ["CART"],
            "formerNames": [],
            "filings": {"recent": {"filingDate": ["2023-08-25", "2026-11-30"]}},
        })
        res = resolve_missing_company_temporally(
            security_name="Carolina Trust Bank",
            ticker="CART",
            sec_min_date="2016-01-04",
            sec_max_date="2019-12-31",
            meta_by_cik={"0001579091": cart_meta},
            intervals_by_cik={"0001579091": cart_ivs},
            ticker_to_ciks={"CART": ["0001579091"]},
            norm_name_to_ciks={"MAPLEBEAR": ["0001579091"]},
        )
        self.assertFalse(res["is_valid"])
        self.assertEqual(res["verdict"], "name_mismatch")

    def test_etf_trust_sponsor_classification(self):
        # Benign ETF/Trust filing under asset manager or series trust should be exempted
        self.assertTrue(is_etf_or_trust_sponsor("iShares ESG Optimized MSCI USA ETF", "BlackRock Institutional Trust Company, N.A."))
        self.assertTrue(is_etf_or_trust_sponsor("Cambria Core Equity ETF", "Cambria Investment Management, L.P."))
        # Operating company mistakenly linked to ETF Series Solutions must NOT be exempted
        self.assertFalse(is_etf_or_trust_sponsor("Spacedev, Inc.", "ETF Series Solutions"))


if __name__ == "__main__":
    unittest.main()
