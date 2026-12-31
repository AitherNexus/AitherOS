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
            "--comment", display, username)
        try:
            subprocess.run(["chpasswd"], input=f"{username}:{request['password']}\n",
                           text=True, check=True)
            if request.get("admin") is True:
                run("usermod", "--append", "--groups", "sudo", username)
        except Exception:
            subprocess.run(["userdel", "--remove", username], check=False)
            raise
        # Once there is more than one account, show the LightDM greeter at boot.
        config = "/etc/lightdm/lightdm.conf.d/50-aither-autologin.conf"
        if os.path.exists(config):
            with open(config, encoding="utf-8") as stream:
                lines = stream.readlines()
            with open(config, "w", encoding="utf-8") as stream:
                for line in lines:
                    if line.lstrip().startswith(("autologin-user=", "autologin-user-timeout=")):
                        stream.write("# " + line)
                    else:
                        stream.write(line)
        print(f"Created {username}.")
    elif action == "delete":
        try:
            entry = pwd.getpwnam(username)
        except KeyError:
            raise SystemExit("That account does not exist.")
        if username in ("root", "debian") or entry.pw_uid < 1000:
            raise SystemExit("Built-in and system accounts cannot be removed here.")
        run("userdel", "--remove", username)
        print(f"Removed {username} and its home folder.")
    else:
        raise SystemExit("Unknown account action.")

if __name__ == "__main__":
    main()
