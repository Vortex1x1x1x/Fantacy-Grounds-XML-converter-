#!/usr/bin/env python3
"""Simple GUI for Fantasy Grounds XML to PDF converter."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from converter import convert_xml_to_pdf


class ConverterApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("FG XML to 5e PDF Converter")
        self.root.geometry("640x240")
        self.root.resizable(False, False)

        self.input_path = tk.StringVar()
        self.output_dir = tk.StringVar()
        self.status = tk.StringVar(value="Select an XML file and output folder.")

        frame = ttk.Frame(root, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Fantasy Grounds XML file:").grid(row=0, column=0, sticky="w")
        ttk.Entry(frame, textvariable=self.input_path, width=64).grid(row=1, column=0, padx=(0, 8), sticky="w")
        ttk.Button(frame, text="Browse XML", command=self.browse_input).grid(row=1, column=1, sticky="ew")

        ttk.Label(frame, text="Output folder:").grid(row=2, column=0, pady=(14, 0), sticky="w")
        ttk.Entry(frame, textvariable=self.output_dir, width=64).grid(row=3, column=0, padx=(0, 8), sticky="w")
        ttk.Button(frame, text="Browse Folder", command=self.browse_output).grid(row=3, column=1, sticky="ew")

        ttk.Button(frame, text="Convert to PDF", command=self.convert, width=24).grid(
            row=4, column=0, pady=(20, 0), sticky="w"
        )

        ttk.Label(frame, textvariable=self.status, foreground="#1f2937", wraplength=600).grid(
            row=5, column=0, columnspan=2, pady=(16, 0), sticky="w"
        )

    def browse_input(self) -> None:
        selected = filedialog.askopenfilename(
            title="Select Fantasy Grounds XML", filetypes=[("XML files", "*.xml"), ("All files", "*.*")]
        )
        if selected:
            self.input_path.set(selected)
            if not self.output_dir.get():
                self.output_dir.set(str(Path(selected).parent))

    def browse_output(self) -> None:
        selected = filedialog.askdirectory(title="Select output folder")
        if selected:
            self.output_dir.set(selected)

    def convert(self) -> None:
        input_value = self.input_path.get().strip()
        output_value = self.output_dir.get().strip()

        if not input_value:
            messagebox.showerror("Missing XML", "Please select an input XML file.")
            return
        if not output_value:
            messagebox.showerror("Missing Output Folder", "Please select an output folder.")
            return

        xml_path = Path(input_value)
        output_dir = Path(output_value)

        if not xml_path.exists() or not xml_path.is_file():
            messagebox.showerror("Invalid XML", "The selected XML file does not exist.")
            return
        if not output_dir.exists() or not output_dir.is_dir():
            messagebox.showerror("Invalid Output Folder", "The selected output folder does not exist.")
            return

        output_pdf = output_dir / f"{xml_path.stem}.pdf"

        try:
            convert_xml_to_pdf(xml_path, output_pdf)
        except Exception as exc:
            self.status.set(f"Conversion failed: {exc}")
            messagebox.showerror("Conversion Failed", f"Could not convert file:\n{exc}")
            return

        self.status.set(f"Success: {output_pdf}")
        messagebox.showinfo("Conversion Complete", f"PDF written to:\n{output_pdf}")


def main() -> None:
    root = tk.Tk()
    ConverterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
