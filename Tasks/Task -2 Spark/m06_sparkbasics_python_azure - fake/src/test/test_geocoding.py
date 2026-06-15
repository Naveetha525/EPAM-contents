import sys
import os

# --------------------------------------------------
# Make src/main/python importable
# --------------------------------------------------
PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "main", "python")
)
sys.path.insert(0, PROJECT_ROOT)

from fill_missing_coords import fill_missing_lat_lon_rows
from geocoding import OpenCageClient


# --------------------------------------------------
# TEST: Mock OpenCage geocode_city
# --------------------------------------------------
def test_fill_missing_lat_lon_rows(monkeypatch):

    # Fake API response
    def fake_geocode_city(self, city, country):
        assert city == "Paris"
        assert country == "France"
        return 48.8566, 2.3522

    # Patch the method
    monkeypatch.setattr(
        OpenCageClient,
        "geocode_city",
        fake_geocode_city
    )

    rows = [
        {"Id": "1", "City": "Paris", "Country": "France"},
        {"Id": "2", "City": "Paris", "Country": "France"},  # same city → dedup
    ]

    result = fill_missing_lat_lon_rows(
        rows=rows,
        api_key="fake-key",
        sleep_seconds=0
    )

    assert result["1"] == (48.8566, 2.3522)
    assert result["2"] == (48.8566, 2.3522)
    assert len(result) == 2
