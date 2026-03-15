from __future__ import annotations

import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

from agent.client import AgentApiClient
from agent.config import settings
from agent.processor import process_directory_once
from agent.state import AgentState


class AgentGui:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Invoice Structurer Agent")
        self.root.geometry("760x520")

        self.input_dir = tk.StringVar(value=settings.watch_dir)
        self.output_dir = tk.StringVar(value=settings.output_dir)
        self.enrollment_token = tk.StringVar(value=settings.enrollment_token)
        self.device_name = tk.StringVar(value=settings.device_name)
        self.api_base_url = tk.StringVar(value=settings.api_base_url)

        self.status_text = tk.Text(self.root, height=18, width=95, state=tk.DISABLED)
        self._build_layout()

    def _build_layout(self) -> None:
        container = tk.Frame(self.root, padx=12, pady=12)
        container.pack(fill=tk.BOTH, expand=True)

        self._row_with_browse(container, "Input directory", self.input_dir, self._browse_input, row=0)
        self._row_with_browse(container, "Output directory", self.output_dir, self._browse_output, row=1)
        self._row_entry(container, "API base URL", self.api_base_url, row=2)
        self._row_entry(container, "Device name", self.device_name, row=3)
        self._row_entry(container, "Enrollment token", self.enrollment_token, row=4)

        action_row = tk.Frame(container)
        action_row.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(12, 8))
        action_row.columnconfigure(0, weight=1)

        self.start_button = tk.Button(action_row, text="Start Processing", command=self._start_processing)
        self.start_button.pack(anchor="e")

        status_label = tk.Label(container, text="Processing log")
        status_label.grid(row=6, column=0, sticky="w", pady=(8, 4))

        self.status_text.grid(row=7, column=0, columnspan=3, sticky="nsew")
        container.rowconfigure(7, weight=1)
        container.columnconfigure(1, weight=1)

    def _row_entry(self, parent: tk.Widget, label: str, value: tk.StringVar, row: int) -> None:
        tk.Label(parent, text=label, width=16, anchor="w").grid(row=row, column=0, sticky="w", pady=4)
        tk.Entry(parent, textvariable=value).grid(row=row, column=1, sticky="ew", pady=4)

    def _row_with_browse(
        self,
        parent: tk.Widget,
        label: str,
        value: tk.StringVar,
        browse_command,
        row: int,
    ) -> None:
        self._row_entry(parent, label, value, row)
        tk.Button(parent, text="Browse", command=browse_command).grid(row=row, column=2, sticky="e", padx=(8, 0), pady=4)

    def _browse_input(self) -> None:
        path = filedialog.askdirectory(initialdir=self.input_dir.get() or ".")
        if path:
            self.input_dir.set(path)

    def _browse_output(self) -> None:
        path = filedialog.askdirectory(initialdir=self.output_dir.get() or ".")
        if path:
            self.output_dir.set(path)

    def _log(self, message: str) -> None:
        self.status_text.configure(state=tk.NORMAL)
        self.status_text.insert(tk.END, message + "\n")
        self.status_text.see(tk.END)
        self.status_text.configure(state=tk.DISABLED)

    def _start_processing(self) -> None:
        input_dir = Path(self.input_dir.get().strip())
        output_dir = Path(self.output_dir.get().strip())
        token = self.enrollment_token.get().strip()
        device_name = self.device_name.get().strip()
        api_base_url = self.api_base_url.get().strip()

        if not input_dir.exists() or not input_dir.is_dir():
            messagebox.showerror("Invalid input", "Please select a valid input directory")
            return
        if not output_dir:
            messagebox.showerror("Invalid output", "Please select a valid output directory")
            return
        if not token:
            messagebox.showerror("Missing token", "Please enter an enrollment token")
            return

        self.start_button.configure(state=tk.DISABLED)
        self._log("Starting processing...")

        threading.Thread(
            target=self._process,
            args=(input_dir, output_dir, token, device_name, api_base_url),
            daemon=True,
        ).start()

    def _process(self, input_dir: Path, output_dir: Path, token: str, device_name: str, api_base_url: str) -> None:
        try:
            client = AgentApiClient(api_base_url)
            enrolled = client.enroll(token, device_name)
            self.root.after(0, lambda: self._log(f"Device enrolled: {enrolled['device_id']}"))
            client.heartbeat()
            state = AgentState(settings.state_db_path)

            results = process_directory_once(
                client=client,
                state=state,
                input_dir=input_dir,
                output_dir=output_dir,
                on_event=lambda message: self.root.after(0, lambda: self._log(message)),
            )
            completed = sum(1 for result in results if result.status == "completed")
            failed = sum(1 for result in results if result.status == "failed")
            skipped = sum(1 for result in results if result.status == "skipped")
            self.root.after(
                0,
                lambda: self._log(
                    f"Finished. Completed={completed}, Failed={failed}, Skipped={skipped}. Output saved to {output_dir}"
                ),
            )
        except Exception as ex:  # noqa: BLE001
            self.root.after(0, lambda: self._log(f"Processing failed: {ex}"))
            self.root.after(0, lambda: messagebox.showerror("Processing failed", str(ex)))
        finally:
            self.root.after(0, lambda: self.start_button.configure(state=tk.NORMAL))

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    AgentGui().run()


if __name__ == "__main__":
    main()