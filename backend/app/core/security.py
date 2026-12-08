import base64
import hashlib
import hmac
import json
import secrets
import time


def hash_device_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def verify_device_key(raw_key: str, expected_hash: str) -> bool:
    return hmac.compare_digest(hash_device_key(raw_key), expected_hash)


def hash_password(password: str, iterations: int = 260_000) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), iterations)
    return f"pbkdf2_sha256${iterations}${salt}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, iterations, salt, expected = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), salt.encode(), int(iterations)
        ).hex()
        return hmac.compare_digest(digest, expected)
    except (TypeError, ValueError):
        return False


def _b64_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + padding)


def create_access_token(payload_data: dict, secret_key: str, ttl_seconds: int = 86400) -> str:
    body = {**payload_data, "exp": int(time.time()) + ttl_seconds}
    body_bytes = json.dumps(body, separators=(",", ":"), sort_keys=True).encode("utf-8")
    body_b64 = _b64_encode(body_bytes)
    sig = hmac.new(secret_key.encode("utf-8"), body_b64.encode("ascii"), hashlib.sha256).digest()
    return f"{body_b64}.{_b64_encode(sig)}"


def verify_access_token(token: str, secret_key: str) -> dict | None:
    try:
        body_b64, sig_b64 = token.split(".", 1)
        expected_sig = hmac.new(
            secret_key.encode("utf-8"), body_b64.encode("ascii"), hashlib.sha256
        ).digest()
        if not hmac.compare_digest(_b64_encode(expected_sig), sig_b64):
            return None
        payload = json.loads(_b64_decode(body_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None
