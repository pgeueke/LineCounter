import os
import queue
import sys
import threading
import tkinter as tk
from collections import defaultdict
from tkinter import filedialog, messagebox, ttk

DEFAULT_EXTENSIONS = ".otxs,.xaml"
DEFAULT_EXCLUDES = "bin, obj"

FONT = ("Segoe UI", 10)
BG = "#F3F5F9"
CARD = "#FFFFFF"
BORDER = "#D5DAE3"
TEXT = "#1F2937"
MUTED = "#6B7280"
ACCENT = "#2563EB"
ACCENT_DARK = "#1E40AF"
ZEBRA = "#F7F9FC"


def parse_list(text):
    return [item.strip() for item in text.split(",") if item.strip()]


def normalize_extensions(text):
    exts = set()
    for item in parse_list(text):
        item = item.lower().lstrip("*")
        exts.add(item if item.startswith(".") else "." + item)
    return exts


def count_lines(path):
    """Nicht leere Codezeilen zählen."""
    count = 0
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.strip():
                count += 1
    return count


def find_files(root, extensions, recursive, excludes, should_stop):
    """Sammelt alle passenden Dateipfade, damit der Fortschritt berechenbar ist."""
    excluded = {e.lower() for e in excludes}
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        if should_stop():
            break
        if recursive:
            dirnames[:] = [d for d in dirnames if d.lower() not in excluded]
        else:
            dirnames[:] = []
        for name in sorted(filenames):
            if os.path.splitext(name)[1].lower() in extensions:
                found.append(os.path.join(dirpath, name))
    return found


def scan(files, should_stop):
    """Liefert (pfad, zeilen) bzw. (pfad, Fehlertext) je Datei."""
    for full in files:
        if should_stop():
            return
        try:
            yield full, count_lines(full)
        except OSError as exc:
            yield full, str(exc)


def format_int(value):
    return f"{value:,}".replace(",", ".")


def enable_high_dpi():
    """Sorgt unter Windows für scharfe Schrift statt skalierter Darstellung."""
    try:
        from ctypes import windll

        windll.shcore.SetProcessDpiAwareness(1)
    except (ImportError, AttributeError, OSError):
        pass


class App(tk.Tk):
    def __init__(self):
        enable_high_dpi()
        super().__init__()
        self.title("Line Counter")
        self._set_icon()
        self.geometry("960x720")
        self.minsize(760, 520)
        self.configure(bg=BG)
        self.stop_flag = False
        self.worker = None
        self.file_count = 0
        self.queue = queue.Queue()
        self._style()
        self._build()
        self.bind("<Return>", lambda _e: self.start() if self.start_btn["state"] == "normal" else None)

    def _set_icon(self):
        # Im PyInstaller-Build liegt die Datei im temporären Entpackordner
        base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        try:
            self.iconbitmap(os.path.join(base, "icon.ico"))
        except tk.TclError:
            pass

    def _style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", font=FONT, background=BG, foreground=TEXT)
        style.configure("Card.TFrame", background=CARD)
        style.configure("Card.TLabel", background=CARD)
        style.configure("Hint.TLabel", background=CARD, foreground=MUTED, font=(FONT[0], 9))
        style.configure("Card.TCheckbutton", background=CARD)
        style.map("Card.TCheckbutton", background=[("active", CARD)])
        style.configure("Section.TLabel", font=(FONT[0], 10, "bold"), foreground=TEXT)
        style.configure(
            "TEntry", fieldbackground="white", bordercolor=BORDER, lightcolor=BORDER,
            darkcolor=BORDER, padding=6,
        )
        style.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)])
        style.configure(
            "TButton", background="white", bordercolor=BORDER, lightcolor="white",
            darkcolor="white", padding=(14, 6), focuscolor="white",
        )
        style.map("TButton", background=[("active", "#EEF2F7"), ("disabled", "#F3F4F6")],
                  foreground=[("disabled", "#9CA3AF")])
        style.configure(
            "Accent.TButton", background=ACCENT, foreground="white", bordercolor=ACCENT,
            lightcolor=ACCENT, darkcolor=ACCENT, font=(FONT[0], 10, "bold"), padding=(22, 7),
        )
        style.map("Accent.TButton",
                  background=[("active", ACCENT_DARK), ("disabled", "#9DB9E8")],
                  foreground=[("disabled", "white")],
                  bordercolor=[("active", ACCENT_DARK), ("disabled", "#9DB9E8")])
        style.configure(
            "Treeview", background="white", fieldbackground="white", rowheight=26,
            borderwidth=0, font=FONT,
        )
        style.map("Treeview", background=[("selected", "#DCE8FB")],
                  foreground=[("selected", TEXT)])
        style.configure(
            "Treeview.Heading", background="#EEF1F6", foreground=TEXT, relief="flat",
            font=(FONT[0], 10, "bold"), padding=(8, 6),
        )
        style.map("Treeview.Heading", background=[("active", "#E2E7EF")])
        style.configure("TProgressbar", troughcolor=BORDER, background=ACCENT,
                        bordercolor=BORDER, lightcolor=ACCENT, darkcolor=ACCENT)

    def _build(self):
        header = tk.Frame(self, bg=ACCENT_DARK)
        header.pack(fill="x")
        tk.Label(header, text="Line Counter", bg=ACCENT_DARK, fg="white",
                 font=(FONT[0], 16, "bold")).pack(anchor="w", padx=20, pady=(12, 0))
        tk.Label(header, text="Zählt nicht-leere Zeilen in Dateien eines Ordners",
                 bg=ACCENT_DARK, fg="#C7D7F5", font=(FONT[0], 10)).pack(
            anchor="w", padx=20, pady=(0, 12))

        self.path_var = tk.StringVar()
        self.ext_var = tk.StringVar(value=DEFAULT_EXTENSIONS)
        self.excl_var = tk.StringVar(value=DEFAULT_EXCLUDES)
        self.recursive_var = tk.BooleanVar(value=True)

        form = ttk.Frame(self, style="Card.TFrame", padding=16)
        form.pack(fill="x", padx=16, pady=(16, 8))
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="Pfad", style="Card.TLabel").grid(row=0, column=0, sticky="w", pady=5)
        ttk.Entry(form, textvariable=self.path_var).grid(row=0, column=1, sticky="ew", padx=10)
        ttk.Button(form, text="Durchsuchen…", command=self.browse).grid(row=0, column=2)

        ttk.Label(form, text="Dateiformate", style="Card.TLabel").grid(row=1, column=0, sticky="w", pady=5)
        ttk.Entry(form, textvariable=self.ext_var).grid(row=1, column=1, sticky="ew", padx=10)
        ttk.Label(form, text="kommagetrennt, z. B. .otxs, .xaml, .sdml",
                  style="Hint.TLabel").grid(row=1, column=2, sticky="w")

        ttk.Label(form, text="Ordner ausschließen", style="Card.TLabel").grid(row=2, column=0, sticky="w", pady=5)
        ttk.Entry(form, textvariable=self.excl_var).grid(row=2, column=1, sticky="ew", padx=10)
        ttk.Label(form, text="kommagetrennt", style="Hint.TLabel").grid(row=2, column=2, sticky="w")

        actions = ttk.Frame(form, style="Card.TFrame")
        actions.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(10, 0))
        ttk.Checkbutton(actions, text="Unterordner einbeziehen", variable=self.recursive_var,
                        style="Card.TCheckbutton").pack(side="left")
        self.stop_btn = ttk.Button(actions, text="Abbrechen", command=self.stop, state="disabled")
        self.stop_btn.pack(side="right")
        self.start_btn = ttk.Button(actions, text="Zählen", command=self.start, style="Accent.TButton")
        self.start_btn.pack(side="right", padx=8)

        self.progress = ttk.Progressbar(self, mode="determinate", maximum=100)
        self.progress.pack(fill="x", padx=16)

        self.status_var = tk.StringVar(value="Bereit.")
        self.total_var = tk.StringVar(value="0 Zeilen in 0 Dateien")
        footer = tk.Frame(self, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        footer.pack(side="bottom", fill="x", padx=16, pady=16)
        tk.Label(footer, textvariable=self.status_var, bg=CARD, fg=MUTED, font=FONT).pack(
            side="left", padx=16, pady=12)
        tk.Label(footer, textvariable=self.total_var, bg=CARD, fg=ACCENT_DARK,
                 font=(FONT[0], 14, "bold")).pack(side="right", padx=16, pady=12)
        tk.Label(footer, text="Summe", bg=CARD, fg=MUTED, font=FONT).pack(side="right")

        body = ttk.PanedWindow(self, orient="vertical")
        body.pack(fill="both", expand=True, padx=16, pady=(8, 0))

        files_frame = ttk.Frame(body)
        ttk.Label(files_frame, text="Dateien", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
        self.tree = self._make_tree(files_frame, [("path", "Datei", 700, "w", True),
                                                  ("lines", "Zeilen", 110, "e", False)])
        body.add(files_frame, weight=4)

        ext_frame = ttk.Frame(body)
        ttk.Label(ext_frame, text="Summen pro Dateiendung", style="Section.TLabel").pack(
            anchor="w", pady=(10, 4))
        self.ext_tree = self._make_tree(ext_frame, [("ext", "Endung", 400, "w", True),
                                                    ("files", "Dateien", 110, "e", False),
                                                    ("lines", "Zeilen", 110, "e", False)], height=4)
        body.add(ext_frame, weight=1)

    def _make_tree(self, parent, columns, height=10):
        tree = ttk.Treeview(parent, columns=[c[0] for c in columns], show="headings", height=height)
        for key, title, width, anchor, stretch in columns:
            tree.heading(key, text=title, anchor=anchor, command=lambda k=key, t=tree: self._sort(t, k))
            tree.column(key, width=width, anchor=anchor, stretch=stretch)
        tree.tag_configure("odd", background=ZEBRA)
        tree.tag_configure("error", foreground="#B42318")
        scroll = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)
        return tree

    @staticmethod
    def _stripe(tree):
        for index, item in enumerate(tree.get_children()):
            tags = [t for t in tree.item(item, "tags") if t != "odd"]
            if index % 2:
                tags.append("odd")
            tree.item(item, tags=tags)

    def _sort(self, tree, column):
        def key(item):
            value = tree.set(item, column)
            digits = value.replace(".", "")
            return (0, int(digits)) if digits.isdigit() else (1, value.lower())

        descending = getattr(tree, "_sort_state", (None, False)) == (column, False)
        for item in sorted(tree.get_children(), key=key, reverse=descending):
            tree.move(item, "", "end")
        tree._sort_state = (column, descending)
        self._stripe(tree)

    def browse(self):
        folder = filedialog.askdirectory(initialdir=self.path_var.get() or None)
        if folder:
            self.path_var.set(os.path.normpath(folder))

    def start(self):
        root = self.path_var.get().strip().strip('"')
        if not os.path.isdir(root):
            messagebox.showerror("Fehler", "Der angegebene Pfad existiert nicht.")
            return
        extensions = normalize_extensions(self.ext_var.get())
        if not extensions:
            messagebox.showerror("Fehler", "Bitte mindestens ein Dateiformat angeben.")
            return

        self.tree.delete(*self.tree.get_children())
        self.ext_tree.delete(*self.ext_tree.get_children())
        self.total_var.set("0 Zeilen in 0 Dateien")
        self.status_var.set("Suche Dateien…")
        self.stop_flag = False
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.progress.configure(value=0)

        args = (root, extensions, self.recursive_var.get(), parse_list(self.excl_var.get()))
        self.worker = threading.Thread(target=self._run, args=args, daemon=True)
        self.worker.start()
        self.after(100, self._poll)

    def stop(self):
        self.stop_flag = True

    def _run(self, root, extensions, recursive, excludes):
        total_lines = 0
        total_files = 0
        processed = 0
        per_ext = defaultdict(lambda: [0, 0])
        batch = []

        def flush():
            nonlocal batch
            if batch:
                self.queue.put(("rows", batch, total_files, total_lines, processed))
                batch = []

        files = find_files(root, extensions, recursive, excludes, lambda: self.stop_flag)
        self.queue.put(("found", len(files)))

        for path, result in scan(files, lambda: self.stop_flag):
            processed += 1
            if isinstance(result, int):
                total_lines += result
                total_files += 1
                stats = per_ext[os.path.splitext(path)[1].lower()]
                stats[0] += 1
                stats[1] += result
            batch.append((path, result))
            if len(batch) >= 50:
                flush()
        flush()
        self.queue.put(("done", dict(per_ext), total_files, total_lines, self.stop_flag))

    def _poll(self):
        try:
            while True:
                kind, *data = self.queue.get_nowait()
                if kind == "found":
                    self.file_count = data[0]
                    self.status_var.set(f"Zähle {format_int(self.file_count)} Dateien…")
                elif kind == "rows":
                    self._add_rows(*data)
                else:
                    self._finish(*data)
                    return
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _add_rows(self, rows, files, lines, processed):
        for path, result in rows:
            if isinstance(result, int):
                self.tree.insert("", "end", values=(path, format_int(result)))
            else:
                self.tree.insert("", "end", values=(path, f"Fehler: {result}"), tags=("error",))
        self._stripe(self.tree)
        self.tree.yview_moveto(1)
        self.progress.configure(value=100 * processed / max(self.file_count, 1))
        self.total_var.set(f"{format_int(lines)} Zeilen in {format_int(files)} Dateien")

    def _finish(self, per_ext, files, lines, aborted):
        for ext, (count, ext_lines) in sorted(per_ext.items()):
            self.ext_tree.insert("", "end", values=(ext, count, format_int(ext_lines)))
        self._stripe(self.ext_tree)
        self.total_var.set(f"{format_int(lines)} Zeilen in {format_int(files)} Dateien")
        self.status_var.set("Abgebrochen." if aborted else "Fertig.")
        if not aborted:
            self.progress.configure(value=100)
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")


if __name__ == "__main__":
    App().mainloop()
