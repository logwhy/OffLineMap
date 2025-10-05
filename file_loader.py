# file_loader.py
# 无变化，复制之前的
import tkinter as tk
from tkinter import filedialog
import os

class FileLoader:
    def load_map_data(self):
        return filedialog.askopenfilename(
            filetypes=[("Map files", "*.png *.jpg *.jpeg *.txt *.json *.geojson"), ("All files", "*.*")]
        )

    def load_error_file(self, current_file):
        return filedialog.askopenfilename(
            initialdir=os.path.dirname(current_file),
            filetypes=[("Error files", "*.txt"), ("All files", "*.*")]
        )

    def parse_error_file(self, error_file):
        errors = []
        try:
            with open(error_file, "r", encoding="utf-8") as f:
                for line in f:
                    parts = line.strip().split("|")
                    if len(parts) >= 4:
                        error_id = int(parts[0])
                        error_type = parts[1]
                        error_desc = parts[2]
                        position = parts[3]
                        if position.startswith("(") and position.endswith(")"):
                            coords = position[1:-1].split(",")
                            if len(coords) == 2:
                                try:
                                    x, y = float(coords[0]), float(coords[1])
                                    errors.append((error_id, error_type, error_desc, (x, y)))
                                except ValueError:
                                    continue
                        else:
                            errors.append((error_id, error_type, error_desc, position))
            return errors
        except Exception as e:
            tk.messagebox.showerror("Error", f"Failed to load error file: {str(e)}")
            return []