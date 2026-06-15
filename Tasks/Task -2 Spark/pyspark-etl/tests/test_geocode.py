from etl.geocode import GeoCoder

def test_geocode():
    g = GeoCoder("demo-key")
    lat, lon = g.get_lat_lon("Test Hotel", "Berlin")
    assert lat is not None
