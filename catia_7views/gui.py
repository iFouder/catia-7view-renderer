"""Small Tkinter front-end for batch rendering.  COM work stays in a worker thread."""

from __future__ import annotations

import os
import queue
import re
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import __version__
from .batch import run_batch
from .models import RenderOptions


def run_gui(initial_input: str | None = None, initial_output: str | None = None) -> int:
    root = tk.Tk()
    root.title("CATIA 7-View Renderer")
    root.geometry("980x700")
    root.minsize(820, 600)

    log_queue: queue.Queue[tuple[str, object]] = queue.Queue()
    stop_event = threading.Event()

    input_var = tk.StringVar(value=initial_input or "")
    output_var = tk.StringVar(value=initial_output or "")
    recursive_var = tk.BooleanVar(value=False)
    fullscreen_var = tk.BooleanVar(value=True)
    show_all_var = tk.BooleanVar(value=True)
    contact_var = tk.BooleanVar(value=True)
    overwrite_var = tk.BooleanVar(value=True)
    stop_on_error_var = tk.BooleanVar(value=False)
    status_var = tk.StringVar(value="Ready")

    def browse_input() -> None:
        chosen = filedialog.askdirectory(title="Select folder containing CATProduct / 3DXML files")
        if chosen:
            input_var.set(chosen)

    def browse_output() -> None:
        chosen = filedialog.askdirectory(title="Select output folder")
        if chosen:
            output_var.set(chosen)

    def append_log(message: str) -> None:
        log_text.configure(state="normal")
        log_text.insert("end", message + "\n")
        log_text.see("end")
        log_text.configure(state="disabled")

    def worker() -> None:
        try:
            import pythoncom  # type: ignore

            pythoncom.CoInitialize()
        except Exception:
            pass
        try:
            options = RenderOptions(
                fullscreen=fullscreen_var.get(),
                width=None,
                height=None,
                show_all=show_all_var.get(),
                contact_sheet=contact_var.get(),
            )
            summary = run_batch(
                Path(input_var.get().strip()),
                Path(output_var.get().strip()),
                options,
                recursive=recursive_var.get(),
                overwrite=overwrite_var.get(),
                stop_on_error=stop_on_error_var.get(),
                log=lambda message: log_queue.put(("log", message)),
                should_stop=stop_event.is_set,
            )
            log_queue.put(("done", summary))
        except Exception as error:
            log_queue.put(("error", f"{type(error).__name__}: {error}"))
        finally:
            try:
                import pythoncom  # type: ignore

                pythoncom.CoUninitialize()
            except Exception:
                pass

    def start() -> None:
        if not input_var.get().strip() or not output_var.get().strip():
            messagebox.showwarning("Missing folder", "Choose both input and output folders.")
            return
        if not Path(input_var.get().strip()).exists():
            messagebox.showerror("Input not found", "The input folder does not exist.")
            return
        start_button.configure(state="disabled")
        stop_button.configure(state="normal")
        status_var.set("Running…")
        append_log("--- started ---")
        stop_event.clear()
        threading.Thread(target=worker, daemon=True).start()

    def stop() -> None:
        stop_event.set()
        status_var.set("Stopping after the current file…")

    def poll() -> None:
        try:
            while True:
                kind, payload = log_queue.get_nowait()
                if kind == "log":
                    append_log(str(payload))
                    match = re.search(r"\[(\d+)/(\d+)\]", str(payload))
                    if match:
                        done, total = int(match.group(1)), int(match.group(2))
                        progress["value"] = (done / total * 100) if total else 0
                        status_var.set(f"Rendering {done}/{total}…")
                elif kind == "done":
                    summary = payload  # BatchSummary
                    progress["value"] = 100
                    status_var.set(f"Finished: {summary.status}")
                    append_log(f"--- finished: {summary.status} ---")
                    start_button.configure(state="normal")
                    stop_button.configure(state="disabled")
                    messagebox.showinfo(
                        "Batch finished",
                        f"Status: {summary.status}\n"
                        f"OK: {summary.succeeded}  Failed: {summary.failed}  Skipped: {summary.skipped}\n\n"
                        f"Output: {summary.output_dir}",
                    )
                    if summary.status == "ok":
                        try:
                            os.startfile(summary.output_dir)  # type: ignore[attr-defined]
                        except Exception:
                            pass
                    return
                elif kind == "error":
                    status_var.set("Error")
                    append_log(f"FATAL: {payload}")
                    start_button.configure(state="normal")
                    stop_button.configure(state="disabled")
                    messagebox.showerror("Error", str(payload))
                    return
        except queue.Empty:
            pass
        root.after(100, poll)

    header = ttk.Frame(root, padding=10)
    header.grid(row=0, column=0, sticky="nsew")
    ttk.Label(header, text="Input folder (CATProduct / 3DXML):").grid(row=0, column=0, sticky="w")
    ttk.Entry(header, textvariable=input_var, width=90).grid(row=1, column=0, columnspan=3, sticky="ew", pady=2)
    ttk.Button(header, text="Browse…", command=browse_input).grid(row=1, column=3, padx=(6, 0))

    ttk.Label(header, text="Output folder:").grid(row=2, column=0, sticky="w", pady=(8, 0))
    ttk.Entry(header, textvariable=output_var, width=90).grid(row=3, column=0, columnspan=3, sticky="ew", pady=2)
    ttk.Button(header, text="Browse…", command=browse_output).grid(row=3, column=3, padx=(6, 0))

    options = ttk.LabelFrame(header, text="Options", padding=8)
    options.grid(row=4, column=0, columnspan=4, sticky="ew", pady=(8, 0))
    ttk.Checkbutton(options, text="Recurse subfolders", variable=recursive_var).grid(row=0, column=0, sticky="w")
    ttk.Checkbutton(options, text="Full screen (max capture size)", variable=fullscreen_var).grid(row=0, column=1, sticky="w")
    ttk.Checkbutton(options, text="Show all components/bodies", variable=show_all_var).grid(row=0, column=2, sticky="w")
    ttk.Checkbutton(options, text="Contact sheet", variable=contact_var).grid(row=0, column=3, sticky="w")
    ttk.Checkbutton(options, text="Overwrite existing outputs", variable=overwrite_var).grid(row=1, column=0, sticky="w", pady=(4, 0))
    ttk.Checkbutton(options, text="Stop on first error", variable=stop_on_error_var).grid(row=1, column=1, sticky="w", pady=(4, 0))

    controls = ttk.Frame(root, padding=(10, 0, 10, 6))
    controls.grid(row=1, column=0, sticky="ew")
    start_button = ttk.Button(controls, text="Start", command=start)
    start_button.pack(side="left")
    stop_button = ttk.Button(controls, text="Stop", command=stop, state="disabled")
    stop_button.pack(side="left", padx=(6, 0))
    ttk.Label(controls, textvariable=status_var).pack(side="left", padx=(12, 0))

    progress = ttk.Progressbar(root, orient="horizontal", mode="determinate", maximum=100)
    progress.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 6))

    log_frame = ttk.Frame(root, padding=(10, 0, 10, 10))
    log_frame.grid(row=3, column=0, sticky="nsew")
    root.rowconfigure(3, weight=1)
    root.columnconfigure(0, weight=1)
    log_text = tk.Text(log_frame, height=18, wrap="none", state="disabled")
    scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=log_text.yview)
    log_text.configure(yscrollcommand=scrollbar.set)
    log_text.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    footer = ttk.Label(
        root,
        text=f"Requires Windows + CATIA V5 (COM).  Version {__version__}  ·  CATIA performs the opening/rendering.",
        padding=(10, 0, 10, 8),
    )
    footer.grid(row=4, column=0, sticky="ew")

    root.after(100, poll)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(run_gui())
