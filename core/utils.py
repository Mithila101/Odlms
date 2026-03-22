import bcrypt
from django.contrib.auth.hashers import make_password, check_password as dj_check

BCRYPT_PREFIXES = ("$2a$", "$2b$", "$2y$")

def hash_password(raw_password: str) -> str:
    # ✅ New passwords: Django hasher (no 72-byte crash)
    return make_password(raw_password)

def check_password(raw_password: str, stored_hash: str) -> bool:
    if not stored_hash:
        return False

    # ✅ Old database passwords: raw bcrypt hashes start like "$2b$..."
    if stored_hash.startswith(BCRYPT_PREFIXES):
        try:
            return bcrypt.checkpw(raw_password.encode("utf-8"), stored_hash.encode("utf-8"))
        except ValueError:
            return False

    # ✅ New database passwords: Django format (pbkdf2_sha256$, etc.)
    return dj_check(raw_password, stored_hash)

def is_legacy_bcrypt_hash(stored_hash: str) -> bool:
    return bool(stored_hash) and stored_hash.startswith(BCRYPT_PREFIXES)
