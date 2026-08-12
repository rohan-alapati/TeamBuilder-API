import json
import time

import httpx

from app.ingestion.client import RAW_DIR

SETS_URL = "https://pkmn.github.io/smogon/data/sets/gen9.json"
MAX_RETRIES = 5


def fetch_gen9_sets() -> dict:
    """Fetch the pkmn/smogon Gen 9 sets aggregate (every competitive tier in one file),
    caching to data/raw/smogon/gen9.json.

    Unlike PokeApiClient, this is a single ~1MB request, not ~2000 - no concurrency
    semaphore needed, so a plain synchronous function is the right amount of
    machinery here rather than reusing the async client wholesale.
    """
    cache_path = RAW_DIR / "smogon" / "gen9.json"
    if cache_path.exists():
        return json.loads(cache_path.read_text())

    for attempt in range(MAX_RETRIES):
        response = httpx.get(SETS_URL, timeout=30.0)
        if response.status_code == 429 or response.status_code >= 500:
            time.sleep(2**attempt)  # 1s, 2s, 4s, 8s, 16s
            continue
        response.raise_for_status()
        data = response.json()
        break
    else:
        raise RuntimeError(f"Exceeded retries fetching {SETS_URL}")

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(data))
    return data
