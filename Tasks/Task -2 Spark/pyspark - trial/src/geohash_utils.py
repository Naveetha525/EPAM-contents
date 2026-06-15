# import pygeohash as pgh

# def generate_geohash(lat, lon, precision=4):
#     if lat is None or lon is None:
#         return None
#     return pgh.encode(lat, lon, precision=precision)


import pygeohash as pgh

def generate_geohash(lat, lon, precision=4):
    if lat is None or lon is None:
        return None
    try:
        return pgh.encode(float(lat), float(lon), precision=precision)
    except Exception:
        return None
