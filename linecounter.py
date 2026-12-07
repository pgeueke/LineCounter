import os
import queue
import threading
import tkinter as tk
from collections import defaultdict
from tkinter import filedialog, messagebox, ttk

DEFAULT_EXTENSIONS = ".otxs,.xaml"
DEFAULT_EXCLUDES = "bin, obj"


def parse_list(text):
    return [item.strip() for item in text.split(",") if item.strip()]


def normalize_extensions(text):
    exts = set()
    for item in parse_list(text):
        item = item.lower().lstrip("*")
        exts.add(item if item.startswith(".") else "." + item)
    return exts


def count_lines(path):
    """Zählt nicht-leere Zeilen; Binärzeichen werden toleriert."""
    count = 0
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.strip():
                count += 1
    return count


def scan(root, extensions, recursive, excludes, should_stop):
    """Liefert (pfad, zeilen) bzw. (pfad, Fehlertext) je gefundener Datei."""
    excluded = {e.lower() for e in excludes}
    for dirpath, dirnames, filenames in os.walk(root):
        if should_stop():
            return
        if recursive:
            dirnames[:] = [d for d in dirnames if d.lower() not in excluded]
        else:
            dirnames[:] = []
        for name in sorted(filenames):
            if os.path.splitext(name)[1].lower() in extensions:
                full = os.path.join(dirpath, name)
                try:
                    yield full, count_lines(full)
                except OSError as exc:
                    yield full, str(exc)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Line Counter")
        self.geometry("900x650")
        self.minsize(700, 450)
        self.stop_flag = False
        self.worker = None
        self.queue = queue.Queue()
        self._build()

    def _build(self):
        form = ttk.Frame(self, padding=10)
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)

        self.path_var = tk.StringVar()
        self.ext_var = tk.StringVar(value=DEFAULT_EXTENSIONS)
        self.excl_var = tk.StringVar(value=DEFAULT_EXCLUDES)
        self.recursive_var = tk.BooleanVar(value=True)

        ttk.Label(form, text="Pfad:").grid(row=0, column=0, sticky="w", pady=2)
        ttk.Entry(form, textvariable=self.path_var).grid(row=0, column=1, sticky="ew", padx=5)
        ttk.Button(form, text="Durchsuchen…", command=self.browse).grid(row=0, column=2)

        ttk.Label(form, text="Dateiformate:").grid(row=1, column=0, sticky="w", pady=2)
        ttk.Entry(form, textvariable=self.ext_var).grid(row=1, column=1, sticky="ew", padx=5)
        ttk.Label(form, text="kommagetrennt, z. B. .otxs, .xaml, .sdml").grid(row=1, column=2, sticky="w")

        ttk.Label(form, text="Ordner ausschließen:").grid(row=2, column=0, sticky="w", pady=2)
        ttk.Entry(form, textvariable=self.excl_var).grid(row=2, column=1, sticky="ew", padx=5)
        ttk.Label(form, text="kommagetrennt").grid(row=2, column=2, sticky="w")

        ttk.Checkbutton(
            form, text="Unterordner einbeziehen", variable=self.recursive_var
        ).grid(row=3, column=1, sticky="w", padx=5, pady=4)

        buttons = ttk.Frame(form)
        buttons.grid(row=4, column=1, sticky="w", padx=5)
        self.start_btn = ttk.Button(buttons, text="Zählen", command=self.start)
        self.start_btn.pack(side="left")
        self.stop_btn = ttk.Button(buttons, text="Abbrechen", command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", padx=5)

        body = ttk.PanedWindow(self, orient="vertical")
        body.pack(fill="both", expand=True, padx=10, pady=(0, 5))

        files_frame = ttk.Frame(body)
        self.tree = ttk.Treeview(files_frame, columns=("lines", "path"), show="headings")
        self.tree.heading("path", text="Datei")
        self.tree.heading("lines", text="Zeilen")
        self.tree.column("path", anchor="w", width=700)
        self.tree.column("lines", anchor="e", width=100, stretch=False)
        yscroll = ttk.Scrollbar(files_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=yscroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        yscroll.pack(side="right", fill="y")
        body.add(files_frame, weight=4)

        ext_frame = ttk.LabelFrame(body, text="Summen pro Dateiendung")
        self.ext_tree = ttk.Treeview(
            ext_frame, columns=("ext", "files", "lines"), show="headings", height=4
        )
        self.ext_tree.heading("ext", text="Endung")
        self.ext_tree.heading("files", text="Dateien")
        self.ext_tree.heading("lines", text="Zeilen")
        self.ext_tree.column("ext", anchor="w", width=200)
        self.ext_tree.column("files", anchor="e", width=100)
        self.ext_tree.column("lines", anchor="e", width=100)
        self.ext_tree.pack(fill="both", expand=True)
        body.add(ext_frame, weight=1)

        self.status_var = tk.StringVar(value="Bereit.")
        self.total_var = tk.StringVar(value="Summe: 0 Zeilen in 0 Dateien")
        status = ttk.Frame(self, padding=(10, 0, 10, 8))
        status.pack(fill="x")
        ttk.Label(status, textvariable=self.status_var).pack(side="left")
        ttk.Label(status, textvariable=self.total_var, font=("TkDefaultFont", 10, "bold")).pack(
            side="right"
        )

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
        self.total_var.set("Summe: 0 Zeilen in 0 Dateien")
        self.status_var.set("Zähle…")
        self.stop_flag = False
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")

        args = (root, extensions, self.recursive_var.get(), parse_list(self.excl_var.get()))
        self.worker = threading.Thread(target=self._run, args=args, daemon=True)
        self.worker.start()
        self.after(100, self._poll)

    def stop(self):
        self.stop_flag = True

    def _run(self, root, extensions, recursive, excludes):
        total_lines = 0
        total_files = 0
        per_ext = defaultdict(lambda: [0, 0])
        batch = []

        def flush():
            nonlocal batch
            if batch:
                self.queue.put(("rows", batch, total_files, total_lines))
                batch = []

        for path, result in scan(root, extensions, recursive, excludes, lambda: self.stop_flag):
            if isinstance(result, int):
                total_lines += result
                total_files += 1
                stats = per_ext[os.path.splitext(path)[1].lower()]
                stats[0] += 1
                stats[1] += result
            batch.append((path, result))
            if len(batch) >= 200:
                flush()
        flush()
        self.queue.put(("done", dict(per_ext), total_files, total_lines, self.stop_flag))

    def _poll(self):
        try:
            while True:
                kind, *data = self.queue.get_nowait()
                if kind == "rows":
                    self._add_rows(*data)
                else:
                    self._finish(*data)
                    return
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _add_rows(self, rows, files, lines):
        for path, result in rows:
            text = f"{result:,}".replace(",", ".") if isinstance(result, int) else f"Fehler: {result}"
            self.tree.insert("", "end", values=(text, path))
        self.total_var.set(f"Summe: {lines:,} Zeilen in {files} Dateien".replace(",", "."))

    def _finish(self, per_ext, files, lines, aborted):
        for ext, (count, ext_lines) in sorted(per_ext.items()):
            self.ext_tree.insert("", "end", values=(ext, count, f"{ext_lines:,}".replace(",", ".")))
        self.total_var.set(f"Summe: {lines:,} Zeilen in {files} Dateien".replace(",", "."))
        self.status_var.set("Abgebrochen." if aborted else "Fertig.")
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")


if __name__ == "__main__":
    App().mainloop()
