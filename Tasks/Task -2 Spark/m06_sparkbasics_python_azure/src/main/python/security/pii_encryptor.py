import os
from pyspark.sql import DataFrame
from pyspark.sql import functions as F


class PIIEncryptor:
    """
    Utility class for encrypting PII columns using Spark built-in AES encryption.
    """

    @staticmethod
    def _get_key():
        key = os.getenv("AES_ENCRYPTION_KEY")
        if not key:
            raise ValueError("AES_ENCRYPTION_KEY environment variable is not set")
        return key

    @staticmethod
    def encrypt_columns(df: DataFrame, columns: list) -> DataFrame:
        """
        Encrypt only existing PII columns.
        Missing columns are skipped safely.

        :param df: Input DataFrame
        :param columns: List of column names to encrypt
        :return: DataFrame with encrypted columns
        """

        key = PIIEncryptor._get_key()
        encrypted_df = df
        existing_columns = set(df.columns)

        for col_name in columns:
            if col_name in existing_columns:
                encrypted_df = encrypted_df.withColumn(
                    col_name,
                    F.base64(
                        F.expr(
                            f"aes_encrypt(cast({col_name} as string), '{key}')"
                        )
                    )
                )
            else:
                print(f" Column '{col_name}' not found so skipping encryption")

        return encrypted_df
