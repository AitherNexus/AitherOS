#!/usr/bin/env python3
"""First-run country and time-zone setup for Aither OS."""
import json
import os
import pathlib
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox

APP = "Aither OS"
ZONE_TAB = pathlib.Path("/usr/share/zoneinfo/zone.tab")
ISO_JSON = pathlib.Path("/usr/share/iso-codes/json/iso_3166-1.json")
MARKER = pathlib.Path.home() / ".config/aither/first-run-complete"

def load_regions():
    names = {}
    try:
        data = json.loads(ISO_JSON.read_text(encoding="utf-8"))
        for item in data.get("3166-1", []):
            code = item.get("alpha_2")
            name = item.get("name")
            if code and name:
                names[code] = name
    except (OSError, ValueError, TypeError):
        pass
    zones = {}
    try:
        for line in ZONE_TAB.read_text(encoding="utf-8").splitlines():
            if not line or line.startswith("#"):
                continue
            fields = line.split("\t")
            if len(fields) >= 3:
                zone = fields[2].strip()
                for code in fields[0].split(","):
                    zones.setdefault(code, []).append(zone)
    except OSError:
        pass
    countries = sorted(
        ((names.get(code, code), code) for code in zones),
        key=lambda entry: entry[0].casefold()
    )
    return countries, zones

def searchable_combo(parent, values, width=38):
    combo = ttk.Combobox(parent, values=values, width=width, state="normal", font=("Inter", 13))
    all_values = list(values)
    def filter_values(_event=None):
        typed = combo.get()
        if not typed:
            combo.configure(values=all_values)
            return
        matches = [v for v in all_values if typed.casefold() in v.casefold()]
        combo.configure(values=matches or all_values)
    combo.bind("<KeyRelease>", filter_values)
    return combo

def main():
    if MARKER.exists():
        return
    countries, zones = load_regions()
    if not countries:
        messagebox.showerror(APP, "The country and time-zone database is missing. Please install iso-codes and tzdata, then try again.")
        return

    root = tk.Tk()
    root.title("Welcome to Aither OS")
    root.geometry("760x540")
    root.minsize(620, 480)
    root.configure(bg="#f7f5ff")
    root.option_add("*Font", ("Inter", 12))

    shell = tk.Frame(root, bg="#f7f5ff", padx=54, pady=38)
    shell.pack(fill="both", expand=True)

    tk.Label(shell, text="A", fg="#7654d6", bg="#f7f5ff",
             font=("Inter", 42, "bold")).pack(anchor="w")
    tk.Label(shell, text="Welcome to Aither OS", fg="#201a35", bg="#f7f5ff",
             font=("Inter", 25, "bold")).pack(anchor="w", pady=(2, 6))
    tk.Label(shell, text="Let's set your region before you get started.",
             fg="#625b72", bg="#f7f5ff", font=("Inter", 12)).pack(anchor="w", pady=(0, 28))

    tk.Label(shell, text="Country", fg="#302944", bg="#f7f5ff",
             font=("Inter", 11, "bold")).pack(anchor="w")
    country_values = [name for name, _ in countries]
    country = searchable_combo(shell, country_values)
    country.pack(fill="x", ipady=8, pady=(7, 20))

    tk.Label(shell, text="Time zone", fg="#302944", bg="#f7f5ff",
             font=("Inter", 11, "bold")).pack(anchor="w")
    timezone = searchable_combo(shell, [], width=48)
    timezone.pack(fill="x", ipady=8, pady=(7, 8))
    tk.Label(shell, text="Start typing to search. Time zones update when you change country.",
             fg="#756e83", bg="#f7f5ff", font=("Inter", 9)).pack(anchor="w")

    country_codes = {name: code for name, code in countries}
    def update_zones(_event=None):
        selected = country.get()
        code = country_codes.get(selected)
        available = sorted(zones.get(code, [])) if code else []
        timezone.configure(values=available)
        if available:
            current = os.environ.get("TZ", "")
            timezone.set(current if current in available else available[0])
        else:
            timezone.set("")
    country.bind("<<ComboboxSelected>>", update_zones)
    country.set("United States" if "United States" in country_values else country_values[0])
    update_zones()

    status = tk.Label(shell, text="", fg="#b3261e", bg="#f7f5ff",
                      font=("Inter", 10), wraplength=630, justify="left")
    status.pack(anchor="w", pady=(10, 0))

    def finish():
        selected_country = country.get().strip()
        selected_zone = timezone.get().strip()
        code = country_codes.get(selected_country)
        if not code:
            status.config(text="Choose a country from the search results.")
            return
        if selected_zone not in zones.get(code, []):
            status.config(text="Choose a valid time zone for the selected country.")
            return
        try:
            result = subprocess.run(
                ["pkexec", "/bin/bash", "/usr/local/sbin/aither-apply-region", code, selected_zone],
                check=False, text=True, capture_output=True, timeout=90
            )
            if result.returncode != 0:
                detail = (result.stderr or result.stdout or "Permission was not granted.").strip()
                status.config(text="Could not save your region. " + detail[-240:])
                return
            MARKER.parent.mkdir(parents=True, exist_ok=True)
            MARKER.write_text("complete\n", encoding="utf-8")
            root.destroy()
        except (OSError, subprocess.TimeoutExpired) as exc:
            status.config(text=f"Could not save your settings: {exc}")

    button = tk.Button(shell, text="Continue", command=finish,
                       bg="#7654d6", fg="white", activebackground="#6342c2",
                       activeforeground="white", relief="flat", bd=0,
                       font=("Inter", 12, "bold"), padx=28, pady=13,
                       cursor="hand2")
    button.pack(anchor="e", pady=(28, 0))
    root.mainloop()

if __name__ == "__main__":
    main()
