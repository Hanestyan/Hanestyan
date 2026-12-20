"""Unit tests for profile_stats.py."""

from __future__ import annotations

import unittest

from profile_stats import (
    aggregate_monthly_contributions,
    build_stats_payload,
    compute_active_days,
    compute_busiest_day,
    compute_streaks,
    summarize_repositories,
)


class ProfileStatsTests(unittest.TestCase):
    def test_compute_streaks_with_active_and_zero_today(self) -> None:
        days = [
            {"date": "2026-01-01", "count": 2},
            {"date": "2026-01-02", "count": 3},
            {"date": "2026-01-03", "count": 1},
            {"date": "2026-01-04", "count": 0},
            {"date": "2026-01-05", "count": 4},
            {"date": "2026-01-06", "count": 5},
            {"date": "2026-01-07", "count": 0},
        ]
        current, best = compute_streaks(days)
        self.assertEqual(current, 2)
        self.assertEqual(best, 3)

    def test_compute_streaks_empty(self) -> None:
        self.assertEqual(compute_streaks([]), (0, 0))

    def test_active_days_and_busiest_day(self) -> None:
        days = [
            {"date": "2026-01-01", "count": 0},
            {"date": "2026-01-02", "count": 7},
            {"date": "2026-01-03", "count": 14},
            {"date": "2026-01-04", "count": 0},
        ]
        self.assertEqual(compute_active_days(days), (2, 4))
        self.assertEqual(compute_busiest_day(days), 14)

    def test_aggregate_monthly_contributions_marks_peak_and_current(self) -> None:
        days = [
            {"date": "2026-01-10", "count": 5},
            {"date": "2026-01-11", "count": 5},
            {"date": "2026-02-05", "count": 25},
            {"date": "2026-03-01", "count": 8},
        ]
        monthly = aggregate_monthly_contributions(days)
        self.assertEqual(len(monthly), 3)
        self.assertEqual(monthly[0]["label"], "Jan")
        self.assertEqual(monthly[0]["count"], 10)
        self.assertTrue(monthly[1]["is_peak"])
        self.assertFalse(monthly[1]["is_current"])
        self.assertTrue(monthly[2]["is_current"])

    def test_summarize_repositories_ignores_forks(self) -> None:
        repos = [
            {"name": "ai-tool", "isFork": False, "primaryLanguage": {"name": "Python"}},
            {"name": "cv-lab", "isFork": False, "primaryLanguage": {"name": "Python"}},
            {"name": "web-app", "isFork": False, "primaryLanguage": {"name": "TypeScript"}},
            {"name": "forked", "isFork": True, "primaryLanguage": {"name": "Python"}},
        ]
        categories = [
            {"id": "ai-vision", "filter_type": "languages", "languages": ["Python"]},
            {"id": "engineering", "filter_type": "languages", "languages": ["TypeScript", "Java"]},
            {"id": "explore", "filter_type": "total", "languages": []},
        ]
        summary = summarize_repositories(repos, categories)
        self.assertEqual(summary["total_repos"], 3)
        self.assertEqual(summary["language_count"], 2)
        self.assertEqual(summary["categories"]["ai-vision"]["count"], 2)
        self.assertEqual(summary["categories"]["engineering"]["count"], 1)
        self.assertEqual(summary["categories"]["explore"]["count"], 3)

    def test_build_stats_payload(self) -> None:
        weeks = [
            {
                "contributionDays": [
                    {"date": "2026-11-01", "contributionCount": 3, "contributionLevel": "FIRST_QUARTILE"},
                    {"date": "2026-11-02", "contributionCount": 6, "contributionLevel": "SECOND_QUARTILE"},
                ]
            }
        ]
        repos = [{"name": "kiwit", "isFork": False, "primaryLanguage": {"name": "Python"}}]
        categories = [{"id": "explore", "filter_type": "total", "languages": []}]
        payload = build_stats_payload("Hanestyan", weeks, repos, categories)
        self.assertEqual(payload["total_contributions"], 9)
        self.assertEqual(payload["current_streak"], 2)
        self.assertEqual(payload["busiest_day"], 6)


if __name__ == "__main__":
    unittest.main()
