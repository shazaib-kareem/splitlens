"""Optional Tk folder chooser. The scan runs off the interface thread."""
import queue
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .audit import scan
from .report import write_reports


def main():
    window = tk.Tk()
    window.title("SplitLens  /  Dataset check")
    window.resizable(False, False)
    frame = ttk.Frame(window, padding=24)
    frame.grid()
    ttk.Label(frame, text="Check an image dataset", font=("Segoe UI", 16, "bold")).grid(sticky="w")
    ttk.Label(frame, text="Choose the parent folder of train, val or test. Include at least two splits.\n"
                          "Next, pick a separate folder for your local reports.").grid(sticky="w", pady=12)
    previews = tk.BooleanVar(value=False)
    ttk.Checkbutton(frame, text="Embed image previews in the HTML report", variable=previews).grid(sticky="w")
    exact = tk.BooleanVar(value=False)
    ttk.Checkbutton(frame, text="Skip similar image search", variable=exact).grid(sticky="w")
    results = queue.Queue()
    status = tk.StringVar(value="No files selected")
    progress = ttk.Progressbar(frame, mode="indeterminate")

    def worker(source, out, similar, pictures):
        try:
            report = scan(source, similar=similar)
            write_reports(source, out, report, pictures)
            results.put((out / "index.html", f"{len(report['findings'])} findings. Report saved."))
        except Exception as exc:
            results.put((None, str(exc)))

    def check():
        if results.empty():
            window.after(150, check)
            return
        progress.stop()
        run.config(state="normal")
        path, msg = results.get()
        if path is None:
            status.set("Check failed")
            messagebox.showerror("SplitLens", msg)
        else:
            status.set(msg)
            webbrowser.open(path.as_uri())

    def choose():
        source = filedialog.askdirectory(title="Choose dataset folder")
        if not source:
            return
        dest = filedialog.askdirectory(title="Choose report destination outside the dataset")
        if not dest:
            return
        out = Path(dest) / "splitlens-report"
        if out.exists() and not messagebox.askyesno("SplitLens", f"Replace report files in {out}?"):
            return
        run.config(state="disabled")
        status.set("Scanning locally…")
        progress.start()
        threading.Thread(target=worker, args=(source, out, not exact.get(), previews.get())).start()
        window.after(150, check)

    run = ttk.Button(frame, text="Choose folders and scan", command=choose)
    run.grid(sticky="ew", pady=16)
    progress.grid(sticky="ew")
    ttk.Label(frame, textvariable=status).grid(sticky="w", pady=(8, 0))
    window.mainloop()


if __name__ == "__main__":
    main()
