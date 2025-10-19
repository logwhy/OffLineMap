# file_loader.py
import tkinter as tk
from tkinter import filedialog
import os

class FileLoader:
    def load_map_data(self):
        return filedialog.askopenfilename(
            filetypes=[("Map files", "*.png *.jpg *.jpeg *.txt *.json *.geojson"), ("All files", "*.*")]
        )

    # 移除load_error_file和parse_error_file，转用服务器