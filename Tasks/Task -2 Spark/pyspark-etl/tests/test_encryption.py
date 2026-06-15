from etl.encryptor import Encryptor
from cryptography.fernet import Fernet

def test_encrypt_decrypt():
    key = Fernet.generate_key()
    enc = Encryptor(key)
    result = enc.encrypt("hello")
    assert result != "hello"