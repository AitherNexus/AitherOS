#!/usr/bin/env python3
"""Install available updates from the configured Debian package repositories."""
import os
import subprocess
import sys

def main():
    if os.geteuid() != 0:
        raise SystemExit("The updater must run with administrator privileges.")
    env = dict(os.environ)
    env["DEBIAN_FRONTEND"] = "noninteractive"
    commands = [
        ["apt-get", "update"],
        ["apt-get", "-y", "-o", "Dpkg::Options::=--force-confold", "full-upgrade"],
        ["apt-get", "-y", "autoremove"],
    ]
    for command in commands:
        print("$ " + " ".join(command), flush=True)
        result = subprocess.run(command, env=env)
        if result.returncode:
            raise SystemExit(result.returncode)
    print("System package updates completed successfully.")

if __name__ == "__main__":
    main()
