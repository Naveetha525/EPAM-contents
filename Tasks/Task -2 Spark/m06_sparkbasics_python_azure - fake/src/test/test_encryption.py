import sys
from pathlib import Path
import os
import pytest
from pyspark.sql import SparkSession

# 🔹 Fix PYTHONPATH for tests
sys.path.append(
    str(Path(__file__).resolve().parents[2] / "main" / "python")
)

from security.pii_encryptor import PIIEncryptor


@pytest.fixture(scope="session")
def spark():
    spark = (
        SparkSession.builder
        .appName("encryption-unit-test")
        .master("local[1]")
        .getOrCreate()
    )
    yield spark
    spark.stop()


@pytest.fixture(scope="session", autouse=True)
def set_encryption_key():
    os.environ["AES_ENCRYPTION_KEY"] = "TEST_AES_KEY_123456"
    yield
    del os.environ["AES_ENCRYPTION_KEY"]


def test_encrypt_pii_columns(spark):
    data = [
        (1, "John Doe", "9876543210"),
        (2, "Alice", "9123456789"),
    ]

    df = spark.createDataFrame(
        data,
        ["id", "name", "phone"]
    )

    encrypted_df = PIIEncryptor.encrypt_columns(
        df,
        columns=["name", "phone"]
    )

    rows = encrypted_df.collect()

    # 🔐 Assertions
    assert rows[0]["name"] != "John Doe"
    assert rows[0]["phone"] != "9876543210"
    assert rows[1]["name"] != "Alice"
    assert rows[1]["phone"] != "9123456789"

    print("ENCRYPTION TEST COMPLETED")
