import asyncio
import json
import re
from pathlib import Path

import httpx

BASE_URL = "https://pokeapi.co/api/v2"
RAW_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "raw"
MAX_CONCURRENT_REQUESTS = 10
MAX_RETRIES = 5


class PokeApiClient:
    """Fetches PokeAPI resources, caching each raw response to disk.

    Concurrency is capped by a semaphore rather than a fixed rate, and a
    resource already present on disk is never re-fetched -- both properties
    make a partially-completed run safe to just re-run.
    """

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
        self._client = httpx.AsyncClient(base_url=BASE_URL, timeout=30.0)

    async def __aenter__(self) -> "PokeApiClient":
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        await self._client.aclose()

    async def list_resource_ids(self, category: str) -> list[int]:
        """Page through /{category} (following `next`) and return every resource id."""
        ids: list[int] = []
        next_url: str | None = f"/{category}?limit=200"

        while next_url is not None:
            response = await self._client.get(next_url)
            response.raise_for_status()
            page = response.json()

            for entry in page["results"]:
                match = re.search(rf"/{category}/(\d+)/?$", entry["url"])
                if match:
                    ids.append(int(match.group(1)))

            next_url = page["next"]

        return ids

    async def fetch(self, category: str, resource_id: int) -> dict:
        """Fetch /{category}/{resource_id}, using data/raw/{category}/{id}.json as a cache."""
        cache_path = RAW_DIR / category / f"{resource_id}.json"
        if cache_path.exists():
            return json.loads(cache_path.read_text())

        data = await self._fetch_with_retry(f"/{category}/{resource_id}")

        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(data))
        return data

    async def _fetch_with_retry(self, path: str) -> dict:
        for attempt in range(MAX_RETRIES):
            async with self._semaphore:
                response = await self._client.get(path)

            if response.status_code == 429 or response.status_code >= 500:
                await asyncio.sleep(2**attempt)  # 1s, 2s, 4s, 8s, 16s
                continue

            response.raise_for_status()
            return response.json()

        raise RuntimeError(f"Exceeded retries fetching {path}")
