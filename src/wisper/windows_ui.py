"""Shared native widgets for settings and meeting windows."""
import tkinter as tk
from tkinter import ttk

BG, FG, PANEL, MUTED = "#1e1e2e", "#cdd6f4", "#313244", "#a6adc8"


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


def text_area(parent, **kwargs):
    kwargs.setdefault("height", 8)
    return tk.Text(parent, wrap="word", bg=PANEL, fg=FG, insertbackground=FG,
                   font=("Segoe UI", 10), padx=10, pady=10, relief="flat", undo=True, **kwargs)


def scroll_form(parent):
    canvas = tk.Canvas(parent, bg=BG, highlightthickness=0)
    bar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    bar.pack(side="right", fill="y")
    canvas.pack(fill="both", expand=True)
    canvas.configure(yscrollcommand=bar.set)
    frame = ttk.Frame(canvas, padding=16)
    item = canvas.create_window((0, 0), window=frame, anchor="nw")
    canvas.bind("<Configure>", lambda event: canvas.itemconfigure(item, width=event.width))
    frame.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<MouseWheel>", lambda event: canvas.yview_scroll(-int(event.delta / 120), "units"))
    frame.columnconfigure(1, weight=1)
    return frame
