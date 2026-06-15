# import os
# import time
# import json
# import logging
# from typing import Dict, Tuple, Optional, Iterable, List
# from urllib.parse import urlencode
 
# import requests
 
# OPENCAGE_URL = "https://api.opencagedata.com/geocode/v1/json"
 
# logger = logging.getLogger(__name__)
# logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
 
 
# def _normalize(text: Optional[str]) -> str:
#     return (text or "").strip().lower()
 
 
# def make_key(name: Optional[str],
#              address: Optional[str],
#              city: Optional[str],
#              country: Optional[str]) -> str:
#     """Stable, dedup key for a location."""
#     parts = [_normalize(p) for p in (name, address, city, country)]
#     parts = [p for p in parts if p]  # drop empties
#     return " | ".join(parts)
 
 
# class OpenCageClient:
#     """
#     Lightweight OpenCage Geocoding client.
#     - Reads API key from env var OPENCAGE_API_KEY unless passed explicitly.
#     - Caches results in-memory to avoid repeated API calls.
#     - Provides geocode() and bulk helpers.
#     - Adds a small pause between calls to respect free-tier limits.
#     """
 
#     def __init__(
#         self,
#         api_key: Optional[str] = None,
#         pause_seconds: float = 1.2,
#         timeout_sec: int = 30,
#         session: Optional[requests.Session] = None,
#         max_retries: int = 2,
#         backoff_seconds: float = 1.5,
#     ):
#         self.api_key = api_key or os.getenv("OPENCAGE_API_KEY")
#         if not self.api_key:
#             raise ValueError("OPENCAGE_API_KEY is not set. Export it or pass api_key to OpenCageClient().")
 
#         self.pause_seconds = float(pause_seconds)
#         self.timeout_sec = int(timeout_sec)
#         self.session = session or requests.Session()
#         self.max_retries = int(max_retries)
#         self.backoff_seconds = float(backoff_seconds)
 
#         # Simple in-memory cache: key -> (lat, lon)
#         self.cache: Dict[str, Tuple[float, float]] = {}
 
#     def _request(self, params: Dict) -> Optional[dict]:
#         """HTTP GET with tiny retry/backoff."""
#         last_err = None
#         url = OPENCAGE_URL + "?" + urlencode(params)
#         for attempt in range(self.max_retries + 1):
#             try:
#                 resp = self.session.get(OPENCAGE_URL, params=params, timeout=self.timeout_sec)
#                 if resp.status_code == 200:
#                     return resp.json()
#                 else:
#                     logger.warning("OpenCage HTTP %s: %s", resp.status_code, resp.text[:300])
#                     # 402/429 etc. Probably rate/plan issue; break or backoff
#                     if resp.status_code in (402, 429, 500, 503):
#                         time.sleep(self.backoff_seconds * (attempt + 1))
#                         continue
#                     break
#             except Exception as e:
#                 last_err = e
#                 logger.warning("OpenCage request error (attempt %s): %s", attempt + 1, e)
#                 time.sleep(self.backoff_seconds * (attempt + 1))
#         if last_err:
#             logger.error("OpenCage request failed: %s", last_err)
#         return None
 
#     def geocode(
#         self,
#         name: Optional[str],
#         address: Optional[str],
#         city: Optional[str],
#         country: Optional[str],
#     ) -> Optional[Tuple[float, float]]:
#         """
#         Returns (lat, lon) or None.
#         Caches by normalized key. Adds a small polite pause after each call.
#         """
#         key = make_key(name, address, city, country)
#         if not key:
#             logger.info("Insufficient data to geocode (all fields empty).")
#             return None
 
#         if key in self.cache:
#             return self.cache[key]
 
#         query = ", ".join([p for p in (name, address, city, country) if p])
 
#         params = {
#             "key": self.api_key,
#             "q": query,
#             "limit": 1,
#             "no_annotations": 1,
#         }
 
#         data = self._request(params)
#         if data:
#             results = data.get("results") or []
#             if results:
#                 geom = results[0].get("geometry") or {}
#                 lat = geom.get("lat")
#                 lng = geom.get("lng")
#                 if lat is not None and lng is not None:
#                     lat, lng = float(lat), float(lng)
#                     self.cache[key] = (lat, lng)
#                     time.sleep(self.pause_seconds)  # respect rate limits
#                     return lat, lng
#                 else:
#                     logger.info("No lat/lng in first result for query: %s", query)
#             else:
#                 logger.info("No results for query: %s", query)
 
#         # Be polite even on errors
#         time.sleep(self.pause_seconds)
#         return None
 
#     def bulk_fill_missing(
#         self,
#         items: Dict[str, Dict[str, Optional[str]]],
#         id_field: str = "id",
#     ) -> Dict[str, Tuple[float, float]]:
#         """
#         items: mapping record_id -> { 'Name':..., 'Address':..., 'City':..., 'Country':... }
#         Returns: mapping record_id -> (lat, lon) for those that resolved.
#         Deduplicates by normalized location key, then fans out to all matching ids.
#         """
#         # Build unique keys
#         key_to_ids: Dict[str, List[str]] = {}
#         key_to_inputs: Dict[str, Tuple[Optional[str], Optional[str], Optional[str], Optional[str]]] = {}
 
#         for rid, r in items.items():
#             key = make_key(r.get("Name"), r.get("Address"), r.get("City"), r.get("Country"))
#             if not key:
#                 continue
#             key_to_ids.setdefault(key, []).append(rid)
#             key_to_inputs[key] = (r.get("Name"), r.get("Address"), r.get("City"), r.get("Country"))
 
#         resolved: Dict[str, Tuple[float, float]] = {}
#         for key, ids in key_to_ids.items():
#             name, address, city, country = key_to_inputs[key]
#             coord = self.geocode(name, address, city, country)
#             if coord:
#                 for rid in ids:
#                     resolved[rid] = coord
 
#         return resolved



# import os
# import time
# import requests


# class OpenCageClient:
#     def __init__(self, api_key=None, pause_seconds=1.2):
#         self.api_key = api_key or os.getenv("OPENCAGE_API_KEY")
#         if not self.api_key:
#             raise ValueError("OPENCAGE_API_KEY is not set")

#         self.pause_seconds = pause_seconds
#         self.url = "https://api.opencagedata.com/geocode/v1/json"

#     def geocode(self, city, country=None):
#         if not city:
#             return None, None

#         query = f"{city}, {country}" if country else city

#         params = {
#             "q": query,
#             "key": self.api_key,
#             "limit": 1,
#             "no_annotations": 1,
#         }

#         resp = requests.get(self.url, params=params, timeout=10)
#         if resp.status_code != 200:
#             return None, None

#         results = resp.json().get("results")
#         if not results:
#             return None, None

#         geo = results[0]["geometry"]
#         time.sleep(self.pause_seconds)
#         return geo["lat"], geo["lng"]


import time
import requests


class OpenCageClient:
    def __init__(self, api_key: str, pause_seconds: float = 1.2):
        if not api_key:
            raise ValueError("OPENCAGE_API_KEY is missing")
        self.api_key = api_key
        self.pause = pause_seconds
        self.base_url = "https://api.opencagedata.com/geocode/v1/json"

    def geocode_city(self, city: str, country: str):
        query = f"{city}, {country}"
        params = {
            "q": query,
            "key": self.api_key,
            "limit": 1,
            "no_annotations": 1,
        }

        resp = requests.get(self.base_url, params=params, timeout=20)
        resp.raise_for_status()
        data = resp.json()

        time.sleep(self.pause)

        if data["results"]:
            g = data["results"][0]["geometry"]
            return g["lat"], g["lng"]

        return None, None
