"""API client for Teamcraft, Universalis, and Lodestone services."""

import json
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import requests

from ..config import get_config


class APIError(Exception):
    """API request error."""
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class CacheManager:
    """Simple file-based cache for API responses."""

    def __init__(self, cache_dir: Path, ttl_seconds: int = 3600):
        self.cache_dir = cache_dir
        self.ttl_seconds = ttl_seconds
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _get_cache_path(self, key: str) -> Path:
        # Create a safe filename from the key
        safe_key = key.replace("/", "_").replace(":", "_").replace("?", "_")[:200]
        return self.cache_dir / f"{safe_key}.json"

    def get(self, key: str) -> Any | None:
        """Get cached value if not expired."""
        cache_path = self._get_cache_path(key)
        if not cache_path.exists():
            return None

        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                cached = json.load(f)
                if time.time() - cached.get("timestamp", 0) < self.ttl_seconds:
                    return cached.get("data")
        except (json.JSONDecodeError, OSError):
            pass
        return None

    def set(self, key: str, data: Any) -> None:
        """Cache a value."""
        cache_path = self._get_cache_path(key)
        try:
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump({"timestamp": time.time(), "data": data}, f)
        except OSError:
            pass  # Silently fail if we can't write cache

    def clear(self) -> None:
        """Clear all cached data."""
        for cache_file in self.cache_dir.glob("*.json"):
            cache_file.unlink(missing_ok=True)


class BaseAPIClient:
    """Base API client with common functionality."""

    def __init__(self, base_url: str, cache: CacheManager | None = None):
        self.base_url = base_url.rstrip("/")
        self.cache = cache
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Teamcraft-CLI/1.0",
            "Accept": "application/json",
        })

    def _request(
        self,
        method: str,
        endpoint: str,
        params: dict | None = None,
        use_cache: bool = True,
        **kwargs
    ) -> Any:
        """Make an API request."""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        cache_key = f"{method}:{url}:{json.dumps(params, sort_keys=True)}" if params else f"{method}:{url}"

        # Check cache for GET requests
        if method.upper() == "GET" and use_cache and self.cache:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return cached

        try:
            response = self.session.request(method, url, params=params, **kwargs)
            response.raise_for_status()
            data = response.json()

            # Cache successful GET responses
            if method.upper() == "GET" and use_cache and self.cache:
                self.cache.set(cache_key, data)

            return data
        except requests.exceptions.HTTPError as e:
            raise APIError(f"HTTP error: {e}", response.status_code)
        except requests.exceptions.RequestException as e:
            raise APIError(f"Request failed: {e}")
        except json.JSONDecodeError:
            raise APIError("Invalid JSON response")

    def get(self, endpoint: str, params: dict | None = None, **kwargs) -> Any:
        """Make a GET request."""
        return self._request("GET", endpoint, params, **kwargs)

    def post(self, endpoint: str, data: dict | None = None, **kwargs) -> Any:
        """Make a POST request."""
        return self._request("POST", endpoint, json=data, use_cache=False, **kwargs)


class TeamcraftAPIClient(BaseAPIClient):
    """Client for the Teamcraft API."""

    def __init__(self, cache: CacheManager | None = None):
        config = get_config()
        base_url = config.get("api.teamcraft_base", "https://api.ffxivteamcraft.com")
        super().__init__(base_url, cache)

    def search(
        self,
        query: str,
        content_type: str = "Item",
        lang: str | None = None,
        filters: str | None = None,
        limit: int = 25,
    ) -> list[dict]:
        """Search for items, recipes, actions, etc."""
        config = get_config()
        lang = lang or config.language

        params = {
            "query": query,
            "type": content_type,
            "lang": lang,
        }
        if filters:
            params["filters"] = filters

        try:
            results = self.get("/search", params)
            return results[:limit] if isinstance(results, list) else []
        except APIError:
            return []

    def get_list(self, list_id: str) -> dict | None:
        """Get a crafting list by ID."""
        try:
            return self.get(f"/list/{list_id}")
        except APIError:
            return None


class UniversalisClient(BaseAPIClient):
    """Client for the Universalis market board API."""

    def __init__(self, cache: CacheManager | None = None):
        config = get_config()
        base_url = config.get("api.universalis_base", "https://universalis.app/api/v2")
        super().__init__(base_url, cache)

    def get_market_data(
        self,
        item_ids: int | list[int],
        world_or_dc: str | None = None,
        hq: bool | None = None,
        listings: int = 10,
        entries: int = 20,
    ) -> dict:
        """Get current market listings for items."""
        config = get_config()
        world_or_dc = world_or_dc or config.world or config.datacenter or "Aether"

        if isinstance(item_ids, list):
            item_param = ",".join(str(i) for i in item_ids)
        else:
            item_param = str(item_ids)

        params = {
            "listings": listings,
            "entries": entries,
        }
        if hq is not None:
            params["hq"] = str(hq).lower()

        return self.get(f"/{world_or_dc}/{item_param}", params)

    def get_history(
        self,
        item_id: int,
        world_or_dc: str | None = None,
        entries_within: int | None = None,
    ) -> dict:
        """Get sale history for an item."""
        config = get_config()
        world_or_dc = world_or_dc or config.world or config.datacenter or "Aether"

        params = {}
        if entries_within:
            params["entriesWithin"] = entries_within

        return self.get(f"/history/{world_or_dc}/{item_id}", params)

    def get_tax_rates(self, world: str) -> dict:
        """Get current tax rates for a world."""
        return self.get(f"/tax-rates", {"world": world})

    def get_least_recently_updated(
        self,
        world_or_dc: str | None = None,
        entries: int = 50,
    ) -> dict:
        """Get items that haven't been updated recently."""
        config = get_config()
        world_or_dc = world_or_dc or config.world or config.datacenter or "Aether"
        return self.get(f"/extra/stats/least-recently-updated", {"world": world_or_dc, "entries": entries})


class LodestoneClient(BaseAPIClient):
    """Client for Lodestone character/FC lookups via Teamcraft's Lodestone API."""

    def __init__(self, cache: CacheManager | None = None):
        # Using Teamcraft's lodestone-api service endpoint
        base_url = "https://lodestone.ffxivteamcraft.com"
        super().__init__(base_url, cache)

    def search_character(
        self,
        name: str,
        server: str | None = None,
    ) -> list[dict]:
        """Search for a character by name."""
        params = {"name": name}
        if server:
            params["server"] = server

        try:
            result = self.get("/Character/Search", params)
            return result.get("Results", []) if isinstance(result, dict) else []
        except APIError:
            return []

    def get_character(
        self,
        character_id: int,
        include_achievements: bool = False,
        include_classjobs: bool = True,
    ) -> dict | None:
        """Get detailed character information."""
        data = []
        if include_achievements:
            data.append("AC")
        if include_classjobs:
            data.append("CJ")

        params = {}
        if data:
            params["data"] = ",".join(data)

        try:
            return self.get(f"/Character/{character_id}", params)
        except APIError:
            return None

    def search_free_company(
        self,
        name: str,
        server: str | None = None,
    ) -> list[dict]:
        """Search for a Free Company by name."""
        params = {"name": name}
        if server:
            params["server"] = server

        try:
            result = self.get("/FreeCompany/Search", params)
            return result.get("Results", []) if isinstance(result, dict) else []
        except APIError:
            return []

    def get_free_company(self, fc_id: int) -> dict | None:
        """Get detailed Free Company information."""
        try:
            return self.get(f"/FreeCompany/{fc_id}")
        except APIError:
            return None


# Client factory functions
def get_teamcraft_client() -> TeamcraftAPIClient:
    """Get a Teamcraft API client instance."""
    config = get_config()
    cache = None
    if config.get("cache.enabled", True):
        cache = CacheManager(
            config.cache_dir / "teamcraft",
            ttl_seconds=config.get("cache.ttl_seconds", 3600)
        )
    return TeamcraftAPIClient(cache)


def get_universalis_client() -> UniversalisClient:
    """Get a Universalis API client instance."""
    config = get_config()
    cache = None
    if config.get("cache.enabled", True):
        cache = CacheManager(
            config.cache_dir / "universalis",
            ttl_seconds=config.get("cache.ttl_seconds", 300)  # Market data expires faster
        )
    return UniversalisClient(cache)


def get_lodestone_client() -> LodestoneClient:
    """Get a Lodestone API client instance."""
    config = get_config()
    cache = None
    if config.get("cache.enabled", True):
        cache = CacheManager(
            config.cache_dir / "lodestone",
            ttl_seconds=config.get("cache.ttl_seconds", 3600)
        )
    return LodestoneClient(cache)
