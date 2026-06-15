import sys
import os

# --------------------------------------------------
# Add python_deps.zip to PYTHONPATH
# --------------------------------------------------
PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "main")
)

ZIP_PATH = os.path.join(PROJECT_ROOT, "python_deps.zip")

assert os.path.exists(ZIP_PATH), f"ZIP not found at {ZIP_PATH}"

sys.path.insert(0, ZIP_PATH)

# --------------------------------------------------
# Import from utils INSIDE zip
# --------------------------------------------------
from utils.geohash_utils import generate_geohash


def test_geohash_precision_4():
    lat = 40.7128
    lng = -74.0060

    gh = generate_geohash(lat, lng, precision=4)

    assert gh is not None
    assert isinstance(gh, str)
    assert len(gh) == 4


def test_geohash_precision_6():
    lat = 40.7128
    lng = -74.0060

    gh = generate_geohash(lat, lng, precision=6)

    assert gh is not None
    assert len(gh) == 6


def test_geohash_invalid_input():
    gh = generate_geohash(None, None, precision=4)
    assert gh is None


def test_geohash_partial_null():
    gh = generate_geohash(12.9716, None, precision=4)
    assert gh is None
