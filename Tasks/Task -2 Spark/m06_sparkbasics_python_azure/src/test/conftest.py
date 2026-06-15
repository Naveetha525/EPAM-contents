import pytest
from pyspark.sql import SparkSession


@pytest.fixture(scope="session")
def spark():
    """
    Creates a local SparkSession for unit tests.
    Runs once per test session and shared across all tests.
    """

    spark = (
        SparkSession.builder
        .master("local[2]")
        .appName("sparkbasics-unit-tests")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("ERROR")

    yield spark

    spark.stop()
