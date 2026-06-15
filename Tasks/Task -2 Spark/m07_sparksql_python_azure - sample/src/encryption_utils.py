from pyspark.sql import DataFrame
from pyspark.sql.functions import col, udf
from pyspark.sql.types import StringType
from cryptography.fernet import Fernet

class EncryptionUtils:
    key = Fernet.generate_key()
    fernet = Fernet(key)

    @staticmethod
    def encrypt_text(text):
        if text is None: return None
        return EncryptionUtils.fernet.encrypt(text.encode()).decode()

    @staticmethod
    def decrypt_text(text):
        if text is None: return None
        return EncryptionUtils.fernet.decrypt(text.encode()).decode()

    @staticmethod
    def encrypt_df(df: DataFrame, cols: list):
        for c in cols:
            encrypt_udf = udf(lambda x: EncryptionUtils.encrypt_text(x), StringType())
            df = df.withColumn(c, encrypt_udf(col(c)))
        return df

    @staticmethod
    def decrypt_df(df: DataFrame, cols: list):
        for c in cols:
            decrypt_udf = udf(lambda x: EncryptionUtils.decrypt_text(x), StringType())
            df = df.withColumn(c, decrypt_udf(col(c)))
        return df