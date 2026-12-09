from __future__ import annotations

import os
from typing import Any

import requests

from src.config import API_BASE_URL, API_TIMEOUT_SECONDS


class ApiFootballError(RuntimeError):
    """Raised when API-Football returns an unusable response."""


class ApiFootballClient:
    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = (api_key or os.getenv("API_FOOTBALL_KEY", "")).strip()
        if not self.api_key:
            raise ApiFootballError(
                "API_FOOTBALL_KEY is missing. Add it as an environment variable or GitHub Actions secret."
            )
        self.session = requests.Session()
        self.session.headers.update(
            {
                "x-apisports-key": self.api_key,
                "Accept": "application/json",
                "User-Agent": "API-Football-Daily-Reports/1.0",
            }
        )

    def fetch_fixtures(self, day: str, timezone: str = "Asia/Tehran") -> list[dict[str, Any]]:
        """Fetch all fixtures for one provider-local calendar date."""
        url = f"{API_BASE_URL}/fixtures"
        try:
            response = self.session.get(
                url,
                params={"date": day, "timezone": timezone},
                timeout=API_TIMEOUT_SECONDS,
            )
            if response.status_code == 204:
                print(f"[API] {day}: no fixtures (HTTP 204).")
                return []
            response.raise_for_status()
            payload = response.json()
        except requests.Timeout as exc:
            raise ApiFootballError(f"API-Football request timed out for {day}.") from exc
        except requests.HTTPError as exc:
            body = response.text[:500] if "response" in locals() else str(exc)
            raise ApiFootballError(
                f"API-Football HTTP {response.status_code} for {day}: {body}"
            ) from exc
        except requests.RequestException as exc:
            raise ApiFootballError(f"Could not reach API-Football for {day}: {exc}") from exc
        except ValueError as exc:
            raise ApiFootballError(f"API-Football returned invalid JSON for {day}.") from exc

        if not isinstance(payload, dict):
            raise ApiFootballError("API-Football response is not a JSON object.")

        errors = payload.get("errors")
        if errors:
            raise ApiFootballError(f"API-Football reported errors: {errors}")

        fixtures = payload.get("response")
        if not isinstance(fixtures, list):
            raise ApiFootballError(
                f"Unexpected fixtures response for {day}: 'response' is not a list."
            )

        remaining = response.headers.get("x-ratelimit-requests-remaining")
        if remaining is not None:
            print(f"[API] {day}: {len(fixtures)} fixtures; daily requests remaining: {remaining}")
        else:
            print(f"[API] {day}: {len(fixtures)} fixtures returned.")
        return [item for item in fixtures if isinstance(item, dict)]
