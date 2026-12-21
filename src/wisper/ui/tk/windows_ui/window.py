import tkinter as tk
from tkinter import ttk

from wisper.ui.tk.windows_ui.constants import BG, FG, PANEL


def window(title: str, geometry: str = "900x660") -> tk.Toplevel:
    win = tk.Toplevel()
    win.title(title)
    win.geometry(geometry)
    win.minsize(680, 480)
    win.configure(bg=BG)
    style = ttk.Style(win)
    style.theme_use("clam")
    style.configure("TFrame", background=BG)
    style.configure("TLabel", background=BG, foreground=FG, font=("Segoe UI", 10))
    style.configure("TButton", font=("Segoe UI", 10), padding=(10, 7))
    style.configure("TCheckbutton", background=BG, foreground=FG, font=("Segoe UI", 10))
    style.map("TCheckbutton", background=[("active", PANEL)])
    style.configure("Treeview", background=BG, fieldbackground=BG, foreground=FG, rowheight=30, font=("Segoe UI", 10))
    style.map("Treeview", background=[("selected", "#365477")])
    win.protocol("WM_DELETE_WINDOW", win.withdraw)
    def escape(event):
        win.tk.call(win.protocol("WM_DELETE_WINDOW"))
        return "break"
    win.bind("<Escape>", escape)
    return win
