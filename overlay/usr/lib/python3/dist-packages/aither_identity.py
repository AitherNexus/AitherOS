"""Aither-owned local identity credential store.

Credentials are independent of /etc/shadow. Linux accounts remain only as
UID/session containers; the LightDM PAM auth stack delegates password checks
to this module.
"""
import base64
import fcntl
import hashlib
import hmac
import json
import os
import pathlib
import re
import tempfile

STORE = pathlib.Path("/var/lib/aither/identity/credentials.json")
USERNAME = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
SCRYPT_N = 1 << 14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_LEN = 32


def _derive(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=SCRYPT_N,
        r=SCRYPT_R, p=SCRYPT_P, dklen=SCRYPT_LEN,
        maxmem=64 * 1024 * 1024,
    )


def _read():
    try:
        with STORE.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        return {"version": 1, "users": {}}
    if data.get("version") != 1 or not isinstance(data.get("users"), dict):
        raise ValueError("Aither identity store is invalid.")
    return data


def _write(data):
    STORE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(STORE.parent, 0o700)
    fd, temporary = tempfile.mkstemp(prefix=".credentials-", dir=str(STORE.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, separators=(",", ":"))
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, 0o600)
        os.replace(temporary, STORE)
        os.chmod(STORE, 0o600)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def set_password(username: str, password: str, display_name: str = "", credential_type: str = "password"):
    if not USERNAME.fullmatch(username):
        raise ValueError("Invalid Aither username.")
    if credential_type == "pin":\n        valid = bool(re.fullmatch(r"\\d{6,12}", password))\n    else:\n        valid = credential_type == "password" and len(password) >= 8 and len(password) <= 1024 and "\n" not in password and "\r" not in password\n    if not valid:
        raise ValueError("Password must be 8–1024 characters and cannot contain line breaks.")
    STORE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock_path = STORE.parent / ".lock"
    with lock_path.open("a+") as lock:
        os.chmod(lock_path, 0o600)
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = _read()
        old = data["users"].get(username, {})
        salt = os.urandom(16)
        data["users"][username] = {
            "salt": base64.b64encode(salt).decode("ascii"),
            "hash": base64.b64encode(_derive(password, salt)).decode("ascii"),
            "active": True,
            "display_name": display_name[:80],
            "kdf": "scrypt",
            "n": SCRYPT_N,
            "r": SCRYPT_R,
            "p": SCRYPT_P,
        }
        _write(data)


def verify_password(username: str, password: str) -> bool:
    if not USERNAME.fullmatch(username) or not password or len(password) > 1024:
        return False
    try:
        record = _read()["users"].get(username)
        if not record or record.get("active") is not True or record.get("kdf") != "scrypt":
            return False
        salt = base64.b64decode(record["salt"], validate=True)
        expected = base64.b64decode(record["hash"], validate=True)
        actual = _derive(password, salt)
        return hmac.compare_digest(actual, expected)
    except (OSError, ValueError, KeyError, TypeError):
        return False


def disable_user(username: str):
    STORE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (STORE.parent / ".lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = _read()
        if username not in data["users"]:
            raise ValueError("Aither account does not exist.")
        data["users"][username]["active"] = False
        _write(data)


def list_users():
    return _read()["users"]
