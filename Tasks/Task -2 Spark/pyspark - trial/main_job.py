# main_job.py

import sys
import traceback

def run_step(step_name, func):
    print(f"\n==============================")
    print(f" Starting step: {step_name}")
    print(f"==============================")
    try:
        func()
        print(f" Completed step: {step_name}")
    except Exception as e:
        print(f" Failed at step: {step_name}")
        traceback.print_exc()
        sys.exit(1)


def main():
    # ---- Imports inside main (important for Spark jobs) ----
    from src.hello_spark import main as hello_spark_main
    from src.check_nulls import main as check_nulls_main
    from src.demo_fill_nulls_local import main as fill_nulls_main
    from src.fill_missing_coords import main as fill_coords_main
    from src.geocoding import main as geocoding_main
    from src.generate_geohash_hotels import main as geohash_hotels_main
    from src.generate_geohash_weather import main as geohash_weather_main
    from src.join_weather_hotels import main as join_main
    from src.encrypt_weather_hotels import main as encrypt_main
    from src.null_analysis_hotels import main as null_analysis_main

    # ---- Execution order ----
    # run_step("Spark sanity check", hello_spark_main)
    # run_step("Null analysis (hotels)", null_analysis_main)
    run_step("Check nulls", check_nulls_main)
    run_step("Fill missing values", fill_nulls_main)
    run_step("Fill missing coordinates", fill_coords_main)
    run_step("Geocoding", geocoding_main)
    run_step("Generate hotel geohashes", geohash_hotels_main)
    run_step("Generate weather geohashes", geohash_weather_main)
    run_step("Join weather & hotels", join_main)
    run_step("Encrypt final dataset", encrypt_main)

    print("\n ALL JOBS COMPLETED SUCCESSFULLY ")


if __name__ == "__main__":
    main()
