# import os
# from typing import Optional, Sequence, Tuple, Dict
 
# from pyspark.sql import DataFrame, SparkSession
# from pyspark.sql import functions as F, types as T
 
# from geocoding import OpenCageClient
 
 
# def fill_missing_lat_lon(
#     spark: SparkSession,
#     hotels_df: DataFrame,
#     *,
#     id_col: str = "HotelID",
#     name_col: str = "Name",
#     address_col: str = "Address",
#     city_col: str = "City",
#     country_col: str = "Country",
#     lat_col: str = "Latitude",
#     lon_col: str = "Longitude",
#     api_key: Optional[str] = None,
#     sleep_seconds: float = 1.2,
# ) -> DataFrame:
#     """
#     Finds rows where Latitude/Longitude are NULL, calls OpenCage to resolve them,
#     and fills the missing values. Original column names are preserved.
 
#     Returns a new DataFrame with Latitude/Longitude populated where possible.
#     """
 
#     # 1) Subset: only rows with missing coords
#     missing_df = hotels_df.filter(F.col(lat_col).isNull() | F.col(lon_col).isNull()) \
#                           .select(id_col, name_col, address_col, city_col, country_col) \
#                           .dropDuplicates([id_col])
 
#     # If nothing to do, return original df
#     if missing_df.rdd.isEmpty():
#         return hotels_df
 
#     # 2) Collect small subset to driver (assumption: manageable size)
#     rows = missing_df.collect()
 
#     # 3) Prepare mapping for the client: id -> dict of fields
#     items: Dict[str, Dict[str, Optional[str]]] = {}
#     for r in rows:
#         items[str(r[id_col])] = {
#             "Name": r[name_col],
#             "Address": r[address_col],
#             "City": r[city_col],
#             "Country": r[country_col],
#         }
 
#     # 4) Call OpenCage (deduped internally)
#     client = OpenCageClient(api_key=api_key, pause_seconds=sleep_seconds)
#     resolved = client.bulk_fill_missing(items)  # dict: id -> (lat, lon)
 
#     if not resolved:
#         # Nothing resolved; return as-is
#         return hotels_df
 
#     # 5) Convert resolved map -> DataFrame [id, lat_resolved, lon_resolved]
#     schema = T.StructType(
#         [
#             T.StructField(id_col, T.StringType(), False),
#             T.StructField(f"{lat_col}__resolved", T.DoubleType(), True),
#             T.StructField(f"{lon_col}__resolved", T.DoubleType(), True),
#         ]
#     )
#     resolved_rows = [
#         (str(rid), float(lat), float(lon)) for rid, (lat, lon) in resolved.items()
#     ]
#     resolved_df = spark.createDataFrame(resolved_rows, schema=schema)
 
#     # 6) Join back and coalesce into original columns
#     out = (
#         hotels_df.withColumn(id_col, F.col(id_col).cast("string"))
#         .join(resolved_df, on=id_col, how="left")
#         .withColumn(lat_col, F.coalesce(F.col(lat_col), F.col(f"{lat_col}__resolved")))
#         .withColumn(lon_col, F.coalesce(F.col(lon_col), F.col(f"{lon_col}__resolved")))
#         .drop(f"{lat_col}__resolved", f"{lon_col}__resolved")
#         .withColumn(id_col, F.col(id_col).cast("long"))  # cast back if needed
#     )
#     return out


# from pyspark.sql import functions as F
# from geocoding import OpenCageClient


# def fill_missing_lat_lon(
#     spark,
#     df,
#     city_col,
#     country_col,
#     lat_col,
#     lon_col,
#     api_key=None,
#     sleep_seconds=1.2,
# ):
#     client = OpenCageClient(api_key=api_key, pause_seconds=sleep_seconds)

#     # Rows that actually need API calls
#     missing = (
#         df.filter(F.col(lat_col).isNull() | F.col(lon_col).isNull())
#           .select(city_col, country_col)
#           .dropDuplicates()
#           .collect()
#     )

#     print(f"🌍 Unique locations needing geocoding: {len(missing)}")

#     # Cache: (city, country) → (lat, lon)
#     cache = {}

#     for row in missing:
#         key = (row[city_col], row[country_col])
#         if key in cache:
#             continue

#         lat, lon = client.geocode(row[city_col], row[country_col])
#         cache[key] = (lat, lon)

#     # Apply cached values ONLY where coords are NULL
#     filled = df
#     for (city, country), (lat, lon) in cache.items():
#         if lat is None or lon is None:
#             continue

#         filled = (
#             filled
#             .withColumn(
#                 lat_col,
#                 F.when(
#                     (F.col(city_col) == city)
#                     & (F.col(country_col) == country)
#                     & F.col(lat_col).isNull(),
#                     lat,
#                 ).otherwise(F.col(lat_col)),
#             )
#             .withColumn(
#                 lon_col,
#                 F.when(
#                     (F.col(city_col) == city)
#                     & (F.col(country_col) == country)
#                     & F.col(lon_col).isNull(),
#                     lon,
#                 ).otherwise(F.col(lon_col)),
#             )
#         )

#     return filled


from collections import defaultdict
from geocoding import OpenCageClient


def fill_missing_lat_lon_rows(rows, api_key, sleep_seconds=1.2):
    """
    rows: list of dicts with Id, City, Country
    returns: dict[Id] -> (lat, lon)
    """

    client = OpenCageClient(api_key, sleep_seconds)

    # Deduplicate city+country → ONE API CALL PER CITY
    city_country_map = {}
    for r in rows:
        key = (r["City"], r["Country"])
        city_country_map.setdefault(key, []).append(r["Id"])

    print(f"🌍 Unique city+country API calls needed: {len(city_country_map)}")

    id_to_coords = {}

    for (city, country), ids in city_country_map.items():
        lat, lon = client.geocode_city(city, country)
        if lat is None:
            continue

        for hid in ids:
            id_to_coords[hid] = (lat, lon)

    return id_to_coords
