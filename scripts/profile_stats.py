"""Fetch and aggregate GitHub contribution and repository statistics."""

from __future__ import annotations

from collections import OrderedDict
from datetime import date, datetime, timedelta, timezone
import json
import os
from typing import Any
from urllib import error as urllib_error
from urllib import request as urllib_request

GRAPHQL_ENDPOINT = "https://api.github.com/graphql"
REST_REPOS_URL = "https://api.github.com/users/{username}/repos"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      nodes {
        name
        isFork
        primaryLanguage {
          name
        }
      }
    }
  }
}
"""

MONTH_ABBR = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]

LEVEL_MAP = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}


def flatten_calendar_days(weeks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Flatten GraphQL contributionCalendar weeks into a chronological day list."""
    days: list[dict[str, Any]] = []
    for week in weeks:
        for day in week.get("contributionDays", []):
            raw_level = day.get("contributionLevel", "NONE")
            level = LEVEL_MAP.get(raw_level, int(day.get("level", 0) or 0))
            days.append(
                {
                    "date": day["date"],
                    "count": int(day.get("contributionCount", 0)),
                    "level": level,
                }
            )
    days.sort(key=lambda item: item["date"])
    return days


def compute_streaks(days: list[dict[str, Any]]) -> tuple[int, int]:
    """Return (current_streak, best_streak) in days from sorted contribution days."""
    if not days:
        return 0, 0

    best_streak = 0
    running = 0
    for day in days:
        if day.get("count", 0) > 0:
            running += 1
            if running > best_streak:
                best_streak = running
        else:
            running = 0

    # For current streak, allow the final day (today) to be 0 if yesterday was active.
    idx = len(days) - 1
    if days[idx].get("count", 0) == 0 and idx > 0:
        idx -= 1

    current_streak = 0
    while idx >= 0 and days[idx].get("count", 0) > 0:
        current_streak += 1
        idx -= 1

    return current_streak, best_streak


def compute_active_days(days: list[dict[str, Any]]) -> tuple[int, int]:
    """Return (days_with_contributions, total_days)."""
    active = sum(1 for day in days if day.get("count", 0) > 0)
    return active, len(days)


def compute_busiest_day(days: list[dict[str, Any]]) -> int:
    """Return the highest single-day contribution count."""
    if not days:
        return 0
    return max(int(day.get("count", 0)) for day in days)


def aggregate_monthly_contributions(days: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate daily contributions into the last 12 calendar months."""
    if not days:
        return []

    buckets: OrderedDict[tuple[int, int], int] = OrderedDict()
    for day in days:
        dt = datetime.strptime(day["date"], "%Y-%m-%d")
        key = (dt.year, dt.month)
        buckets[key] = buckets.get(key, 0) + int(day.get("count", 0))

    items = list(buckets.items())[-12:]
    last_idx = len(items) - 1
    max_count = max((count for _, count in items), default=0)

    monthly: list[dict[str, Any]] = []
    for idx, ((year, month), count) in enumerate(items):
        monthly.append(
            {
                "year": year,
                "month": month,
                "label": MONTH_ABBR[month - 1],
                "count": count,
                "is_current": idx == last_idx,
                "is_peak": count == max_count and max_count > 0,
            }
        )
    return monthly


def summarize_repositories(
    repos: list[dict[str, Any]],
    categories: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute repository counts by language and per configured category."""
    lang_counts: dict[str, int] = {}
    public_count = 0

    for repo in repos:
        if repo.get("isFork"):
            continue
        public_count += 1
        primary = repo.get("primaryLanguage")
        lang_name = primary.get("name") if isinstance(primary, dict) else primary
        if lang_name:
            lang_counts[lang_name] = lang_counts.get(lang_name, 0) + 1

    category_stats: dict[str, dict[str, Any]] = {}
    for cat in categories:
        cat_id = cat["id"]
        if cat.get("filter_type") == "total":
            count = public_count
        else:
            langs = set(cat.get("languages", []))
            count = sum(lang_counts.get(lang, 0) for lang in langs)
        category_stats[cat_id] = {
            "count": count,
            "lang_count": len(lang_counts),
        }

    return {
        "total_repos": public_count,
        "language_count": len(lang_counts),
        "languages": lang_counts,
        "categories": category_stats,
    }


def build_stats_payload(
    username: str,
    weeks: list[dict[str, Any]],
    repos: list[dict[str, Any]],
    categories: list[dict[str, Any]],
    total_contributions: int | None = None,
) -> dict[str, Any]:
    """Assemble all processed contribution and repository metrics."""
    days = flatten_calendar_days(weeks)
    current_streak, best_streak = compute_streaks(days)
    active_days, total_days = compute_active_days(days)
    busiest_day = compute_busiest_day(days)
    monthly = aggregate_monthly_contributions(days)
    repo_summary = summarize_repositories(repos, categories)

    computed_total = sum(day["count"] for day in days)
    total = total_contributions if total_contributions is not None else computed_total

    return {
        "username": username,
        "total_contributions": total,
        "current_streak": current_streak,
        "best_streak": best_streak,
        "active_days": active_days,
        "total_days": total_days,
        "busiest_day": busiest_day,
        "weeks": weeks,
        "days": days,
        "monthly": monthly,
        "repos": repo_summary,
    }


def generate_fallback_weeks(reference_date: date | None = None) -> list[dict[str, Any]]:
    """Generate a deterministic 52-week placeholder calendar when offline."""
    end = reference_date or datetime.now(timezone.utc).date()
    # Align start to Sunday 52 weeks ago
    days_since_sunday = (end.weekday() + 1) % 7
    last_sunday = end - timedelta(days=days_since_sunday)
    start_sunday = last_sunday - timedelta(weeks=51)

    weeks: list[dict[str, Any]] = []
    cursor = start_sunday
    for w in range(52):
        week_days: list[dict[str, Any]] = []
        for d in range(7):
            if cursor > end:
                break
            # Deterministic subtle pattern for preview
            seed = (w * 7 + d) % 19
            if seed in (0, 5, 11, 17):
                count, level = 0, "NONE"
            elif seed in (1, 3, 7, 13):
                count, level = 2, "FIRST_QUARTILE"
            elif seed in (2, 8, 14):
                count, level = 5, "SECOND_QUARTILE"
            elif seed in (4, 10, 16):
                count, level = 9, "THIRD_QUARTILE"
            else:
                count, level = 14, "FOURTH_QUARTILE"
            week_days.append(
                {
                    "date": cursor.isoformat(),
                    "contributionCount": count,
                    "contributionLevel": level,
                }
            )
            cursor += timedelta(days=1)
        if week_days:
            weeks.append({"contributionDays": week_days})
    return weeks


def fetch_github_stats(
    username: str,
    categories: list[dict[str, Any]],
    token: str | None = None,
) -> dict[str, Any]:
    """Fetch contribution calendar and repo stats from GitHub, with offline fallback."""
    auth_token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

    if auth_token:
        headers = {
            "Authorization": f"Bearer {auth_token}",
            "Content-Type": "application/json",
            "User-Agent": "github-profile-readme-generator",
        }
        body = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": username}}).encode("utf-8")
        req = urllib_request.Request(GRAPHQL_ENDPOINT, data=body, headers=headers, method="POST")
        with urllib_request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        if "errors" in payload:
            raise RuntimeError(f"GitHub GraphQL error: {payload['errors']}")

        user_data = payload["data"]["user"]
        calendar = user_data["contributionsCollection"]["contributionCalendar"]
        repos = user_data["repositories"]["nodes"]
        return build_stats_payload(
            username=username,
            weeks=calendar["weeks"],
            repos=repos,
            categories=categories,
            total_contributions=calendar["totalContributions"],
        )

    # Without token: try public REST API for repos, use fallback calendar for heatmap
    repos: list[dict[str, Any]] = []
    try:
        url = f"{REST_REPOS_URL.format(username=username)}?per_page=100&type=owner"
        req = urllib_request.Request(
            url,
            headers={"User-Agent": "github-profile-readme-generator"},
        )
        with urllib_request.urlopen(req, timeout=15) as rest_resp:
            if rest_resp.status == 200:
                for repo in json.loads(rest_resp.read().decode("utf-8")):
                    repos.append(
                        {
                            "name": repo.get("name"),
                            "isFork": bool(repo.get("fork")),
                            "primaryLanguage": (
                                {"name": repo["language"]} if repo.get("language") else None
                            ),
                        }
                    )
    except (urllib_error.URLError, TimeoutError, OSError):
        pass

    weeks = generate_fallback_weeks()
    return build_stats_payload(
        username=username,
        weeks=weeks,
        repos=repos,
        categories=categories,
    )
