"""Shared live light/dark styling for Aither's native Tk applications."""
import pathlib
import tkinter as tk
from tkinter import ttk

THEME_FILE = pathlib.Path.home() / ".config/aither/theme"

def current_mode():
    try:
        value = THEME_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        value = "light"
    return value if value in ("light", "dark") else "light"

def apply_tk_theme(root, interval=1200):
    """Apply the current Aither palette and keep open native apps in sync."""
    def update():
        mode = current_mode()
        if getattr(root, "_aither_theme_mode", None) != mode:
            root._aither_theme_mode = mode
            if mode == "dark":
                palette = {
                    "bg": "#171326", "panel": "#28213a", "card": "#332a49",
                    "fg": "#f8f5ff", "muted": "#b9b0ce", "edge": "#514466",
                    "accent": "#b59aff", "accent_fg": "#211735",
                    "input": "#211a31",
                }
            else:
                palette = {
                    "bg": "#f1eef8", "panel": "#ffffff", "card": "#f8f6ff",
                    "fg": "#2a223d", "muted": "#756d84", "edge": "#d9d1e8",
                    "accent": "#7956d8", "accent_fg": "#ffffff",
                    "input": "#ffffff",
                }
            root.configure(bg=palette["bg"])
            style = ttk.Style(root)
            try:
                style.configure("Aither.Treeview", background=palette["panel"],
                                fieldbackground=palette["panel"], foreground=palette["fg"])
                style.configure("Aither.Treeview.Heading", background=palette["card"],
                                foreground=palette["fg"])
            except tk.TclError:
                pass
            def visit(parent):
                for widget in parent.winfo_children():
                    kind = widget.winfo_class()
                    try:
                        if kind in ("Frame", "Labelframe"):
                            widget.configure(bg=palette["bg"])
                        elif kind == "Label":
                            widget.configure(bg=palette["bg"], fg=palette["fg"])
                        elif kind == "Button":
                            widget.configure(bg=palette["card"], fg=palette["fg"],
                                             activebackground=palette["edge"],
                                             activeforeground=palette["fg"])
                        elif kind in ("Entry", "Text", "Listbox"):
                            widget.configure(bg=palette["input"], fg=palette["fg"],
                                             insertbackground=palette["fg"],
                                             selectbackground=palette["accent"],
                                             selectforeground=palette["accent_fg"])
                        elif kind in ("Radiobutton", "Checkbutton"):
                            widget.configure(bg=palette["bg"], fg=palette["fg"],
                                             activebackground=palette["bg"],
                                             selectcolor=palette["card"])
                        elif kind == "Scale":
                            widget.configure(bg=palette["bg"], fg=palette["fg"],
                                             troughcolor=palette["edge"])
                        elif kind == "Canvas":
                            # Keep drawing/photo canvases untouched.
                            pass
                    except tk.TclError:
                        pass
                    visit(widget)
            visit(root)
        if root.winfo_exists():
            root.after(interval, update)
    update()
