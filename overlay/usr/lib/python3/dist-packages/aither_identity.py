"""Aither-owned local identity credential store. Credentials are not /etc/shadow hashes."""
import base64, fcntl, hashlib, hmac, json, os, pathlib, re, tempfile

STORE = pathlib.Path("/var/lib/aither/identity/credentials.json")
USERNAME = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
N, R, P, LENGTH = 1 << 14, 8, 1, 32


def _derive(secret, salt):
    return hashlib.scrypt(secret.encode("utf-8"), salt=salt, n=N, r=R, p=P,
                          dklen=LENGTH, maxmem=64 * 1024 * 1024)


def _read():
    try:
        with STORE.open(encoding="utf-8") as stream:
            data = json.load(stream)
    except FileNotFoundError:
        return {"version": 1, "users": {}}
    if data.get("version") != 1 or not isinstance(data.get("users"), dict):
        raise ValueError("Invalid Aither identity store")
    return data


def _write(data):
    STORE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(STORE.parent, 0o700)
    fd, temp = tempfile.mkstemp(prefix=".credentials-", dir=str(STORE.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, separators=(",", ":"))
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temp, 0o600)
        os.replace(temp, STORE)
        os.chmod(STORE, 0o600)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def set_credential(username, secret, display_name="", method="password"):
    if not isinstance(username, str) or not USERNAME.fullmatch(username):
        raise ValueError("Invalid Aither username")
    if not isinstance(secret, str):
        raise ValueError("Credential must be text")
    if method == "pin":
        valid = bool(re.fullmatch(r"\d{6,12}", secret))
    else:
        valid = method == "password" and 8 <= len(secret) <= 1024 and "\n" not in secret and "\r" not in secret
    if not valid:
        raise ValueError("Password must be 8–1024 characters, or PIN must be 6–12 digits")
    STORE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock_path = STORE.parent / ".lock"
    with lock_path.open("a+") as lock:
        os.chmod(lock_path, 0o600)
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = _read()
        salt = os.urandom(16)
        previous = data["users"].get(username, {})
        display_name = display_name or previous.get("display_name", "")
        data["users"][username] = {
            "salt": base64.b64encode(salt).decode("ascii"),
            "hash": base64.b64encode(_derive(secret, salt)).decode("ascii"),
            "active": True, "credential_type": method,
            "display_name": display_name[:80], "kdf": "scrypt",
            "n": N, "r": R, "p": P,
        }
        _write(data)


def verify_credential(username, secret):
    if (not isinstance(username, str) or not USERNAME.fullmatch(username)
            or not isinstance(secret, str) or not secret or len(secret) > 1024):
        return False
    try:
        record = _read()["users"].get(username)
        if not record or record.get("active") is not True or record.get("kdf") != "scrypt":
            return False
        salt = base64.b64decode(record["salt"], validate=True)
        expected = base64.b64decode(record["hash"], validate=True)
        return hmac.compare_digest(_derive(secret, salt), expected)
    except (OSError, ValueError, KeyError, TypeError):
        return False


def disable_user(username):
    if not isinstance(username, str) or not USERNAME.fullmatch(username):
        raise ValueError("Invalid Aither username")
    STORE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (STORE.parent / ".lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = _read()
        if username not in data["users"]:
            raise ValueError("Aither account does not exist")
        data["users"][username]["active"] = False
        _write(data)


def list_users():
    return _read()["users"]
