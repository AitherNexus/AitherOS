#!/usr/bin/env python3
"""Tests for Aither-owned credential storage and LightDM PAM integration."""
import importlib.util
import os
import pathlib
import tempfile

root = pathlib.Path(__file__).resolve().parents[1]
module_path = root / "overlay/usr/lib/python3/dist-packages/aither_identity.py"
spec = importlib.util.spec_from_file_location("aither_identity", module_path)
identity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(identity)

with tempfile.TemporaryDirectory() as directory:
    identity.STORE = pathlib.Path(directory) / "identity" / "credentials.json"
    identity.set_password("daniel", "Aither-Test-Password-42", "Daniel")
    assert identity.verify_password("daniel", "Aither-Test-Password-42")
    assert not identity.verify_password("daniel", "wrong-password")
    assert not identity.verify_password("unknown", "Aither-Test-Password-42")
    record = identity.list_users()["daniel"]
    assert record["kdf"] == "scrypt" and record["active"] is True
    assert "Aither-Test-Password-42" not in identity.STORE.read_text()
    assert (identity.STORE.stat().st_mode & 0o777) == 0o600
    identity.disable_user("daniel")
    assert not identity.verify_password("daniel", "Aither-Test-Password-42")

pam = (root / "overlay/etc/pam.d/lightdm").read_text()
assert "pam_exec.so expose_authtok quiet /usr/local/libexec/aither-pam-auth" in pam
assert "common-auth" not in pam
assert "common-account" in pam and "common-session" in pam
helper = (root / "overlay/usr/local/libexec/aither-pam-auth").read_text()
assert "PAM_USER" in helper and "verify_password" in helper
account = (root / "overlay/usr/local/sbin/aither-create-account").read_text()
assert "aither-authctl" in account and "chpasswd" not in account
print("PASS: Aither Identity scrypt credentials, locked credential store, account disable, and PAM isolation")
