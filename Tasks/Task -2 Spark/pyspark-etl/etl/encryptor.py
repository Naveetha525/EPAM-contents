from cryptography.fernet import Fernet

class Encryptor:
    def __init__(self, key):
        self.f = Fernet(key)

    def encrypt(self, text):
        if text is None:
            return None
        return self.f.encrypt(text.encode()).decode()