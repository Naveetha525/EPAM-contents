import pygeohash as pgh

def test_geohash():
    h = pgh.encode(52.5200, 13.4050, precision=4)
    assert len(h) == 4