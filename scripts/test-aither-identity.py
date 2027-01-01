#!/usr/bin/env python3
"""Tests for Aither-owned credential storage and PAM integration."""
import importlib.util
import pathlib
import tempfile

root = pathlib.Path(__file__).resolve().parents[1]
module_path = root / "overlay/usr/lib/python3/dist-packages/aither_identity.py"
spec = importlib.util.spec_from_file_location("aither_identity", module_path)
identity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(identity)

with tempfile.TemporaryDirectory() as directory:
    identity.STORE = pathlib.Path(directory) / "identity" / "credentials.json"
    identity.set_credential("daniel", "Aither-Test-Password-42", "Daniel", "password")
    assert identity.verify_credential("daniel", "Aither-Test-Password-42")
    assert not identity.verify_credential("daniel", "wrong-password")
    assert not identity.verify_credential("unknown", "Aither-Test-Password-42")
    assert not identity.verify_credential("daniel", None)
    try:
        identity.set_credential("daniel", None)
        raise AssertionError("Non-text credentials must be rejected")
    except ValueError:
        pass
    assert identity.list_users()["daniel"]["kdf"] == "scrypt"
    assert "Aither-Test-Password-42" not in identity.STORE.read_text()
    assert (identity.STORE.stat().st_mode & 0o777) == 0o600
    identity.set_credential("daniel", "Aither-Test-Password-43")
    assert identity.list_users()["daniel"]["display_name"] == "Daniel"
    assert identity.verify_credential("daniel", "Aither-Test-Password-43")
    identity.set_credential("pinuser", "123456", "PIN User", "pin")
    assert identity.verify_credential("pinuser", "123456")
    assert not identity.verify_credential("pinuser", "12345")
    identity.disable_user("daniel")
    assert not identity.verify_credential("daniel", "Aither-Test-Password-42")

pam = (root / "overlay/etc/pam.d/lightdm").read_text()
common = (root / "overlay/etc/pam.d/common-auth").read_text()
assert "pam_exec.so expose_authtok quiet /usr/local/libexec/aither-pam-auth" in pam
assert "common-auth" not in pam and "common-account" in pam and "common-session" in pam
assert "pam_exec.so expose_authtok quiet /usr/local/libexec/aither-pam-auth" in common
assert "pam_unix.so" not in common
helper = (root / "overlay/usr/local/libexec/aither-pam-auth").read_text()
assert "PAM_USER" in helper and "verify_credential" in helper
account = (root / "overlay/usr/local/sbin/aither-create-account").read_text()
assert "aither-authctl" in account and "chpasswd" not in account and '"--password", "!"' in account
assert '"--groups", "sudo,audio,video"' in account
settings = (root / "overlay/usr/local/bin/aither-settings").read_text()
assert "import sys" in settings and "def change_credential(self)" in settings
assert '"action": "change-credential"' in settings
settings_accounts = (root / "overlay/usr/local/lib/aither/account_admin.py").read_text()
assert "aither-authctl" in settings_accounts and "chpasswd" not in settings_accounts
assert 'action == "change-credential"' in settings_accounts
assert 'input=secret + "\\n"' in settings_accounts
assert '"--password", "!"' in settings_accounts
assert 'aither-authctl", "disable"' in settings_accounts
print("PASS: Aither Identity scrypt password/PIN credentials, locked store, PAM-only authentication, and Settings account provisioning")
