
import secrets
import hashlib


def generate_api_key() -> str:
    random_part = secrets.token_urlsafe(32)

    api_key = f"wh_live_{random_part}"

    return api_key


def hash_api_key(api_key: str) -> str:
    key_hash = hashlib.sha256(
        api_key.encode("utf-8")
    ).hexdigest()

    return key_hash
