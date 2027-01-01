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
        password = request.get("password")
        if not isinstance(password, str) or len(password) < 8 or len(password) > 1024 or "\n" in password or "\r" in password:
            raise SystemExit("The new account password must contain 8–1024 characters.")
        display = str(request.get("display", "")).replace("\n", " ").replace(",", " ").strip()
        if not display:
            display = username
        run("useradd", "--create-home", "--shell", "/bin/bash",
            "--password", "!", "--comment", display, username)
        try:
            subprocess.run(
                ["/usr/local/sbin/aither-authctl", "set-credential", username,
                 "--display-name", display, "--method", "password"],
                input=password + "\n", text=True, check=True,
            )
            if request.get("admin") is True:
                run("usermod", "--append", "--groups", "sudo", username)
        except Exception:
            subprocess.run(["userdel", "--remove", username], check=False)
            raise
        print(f"Created {username}.")
    elif action == "change-credential":
        try:
            pwd.getpwnam(username)
        except KeyError:
            raise SystemExit("That account does not exist.")
        caller = os.environ.get("SUDO_USER", "")
        if caller not in ("", "root") and username != caller:
            raise SystemExit("You can only change your own Aither credential here.")
        secret = request.get("secret")
        method = request.get("method", "password")
        if not isinstance(secret, str) or method not in ("password", "pin"):
            raise SystemExit("Invalid credential request.")
        if method == "password":
            if not 8 <= len(secret) <= 1024 or "\n" in secret or "\r" in secret:
                raise SystemExit("Use a password containing 8–1024 characters.")
        elif not re.fullmatch(r"\d{6,12}", secret):
            raise SystemExit("Use a PIN containing 6–12 digits.")
        subprocess.run(
            ["/usr/local/sbin/aither-authctl", "set-credential", username,
             "--method", method],
            input=secret + "\n", text=True, check=True,
        )
        print("Aither credential updated.")
    elif action == "delete":
        try:
            entry = pwd.getpwnam(username)
        except KeyError:
            raise SystemExit("That account does not exist.")
        if username in ("root", "debian") or entry.pw_uid < 1000:
            raise SystemExit("Built-in and system accounts cannot be removed here.")
        run("/usr/local/sbin/aither-authctl", "disable", username)
        run("userdel", "--remove", username)
        print(f"Removed {username} and its home folder.")
    else:
        raise SystemExit("Unknown account action.")


if __name__ == "__main__":
    main()
