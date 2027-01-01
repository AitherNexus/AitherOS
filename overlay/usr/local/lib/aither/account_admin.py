#!/usr/bin/env python3
"""Privileged account operations for Aither Settings. Input is JSON on stdin."""
import json
import os
import pwd
import re
import subprocess
import sys

def run(*args):
    subprocess.run(args, check=True)

def main():
    if os.geteuid() != 0:
        raise SystemExit("This account helper must run as root.")
    request = json.load(sys.stdin)
    action = request.get("action")
    username = request.get("username", "")
    if not re.fullmatch(r"[a-z_][a-z0-9_-]{0,30}", username):
        raise SystemExit("Invalid username.")
    if action == "create":
        if request.get("password") is None or len(request["password"]) < 8:
            raise SystemExit("The new account password must contain at least 8 characters.")
        if request["password"].startswith("-"):
            raise SystemExit("A password beginning with a hyphen is not supported.")
        display = str(request.get("display", "")).replace("\n", " ").replace(",", " ").strip()
        if not display:
            display = username
        run("useradd", "--create-home", "--shell", "/bin/bash",
            "--password", "!", "--comment", display, username)
        try:
            subprocess.run(
                ["/usr/local/sbin/aither-authctl", "set-credential", username,
                 "--display-name", display, "--method", "password"],
                input=request["password"] + "\\n", text=True, check=True,
            )
            if request.get("admin") is True:
                run("usermod", "--append", "--groups", "sudo", username)
        except Exception:
            subprocess.run(["userdel", "--remove", username], check=False)
            raise
        print(f"Created {username}.")
    elif action == "delete":
        try:
            entry = pwd.getpwnam(username)
        except KeyError:
            raise SystemExit("That account does not exist.")
        if username in ("root", "debian") or entry.pw_uid < 1000:
            raise SystemExit("Built-in and system accounts cannot be removed here.")
        run("/usr/local/sbin/aither-authctl", "disable", username)\n        run("userdel", "--remove", username)
        print(f"Removed {username} and its home folder.")
    else:
        raise SystemExit("Unknown account action.")

if __name__ == "__main__":
    main()
