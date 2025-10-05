# toolbar.py
import tkinter as tk
from tkinter import ttk, Toplevel, Text, Scrollbar

class Toolbar:
    def __init__(self, parent, search_callback, clear_callback):
        self.frame = ttk.Frame(parent)

        # 搜索模式选择
        ttk.Label(self.frame, text="搜索模式:").pack(side=tk.LEFT, padx=(0, 5))
        self.search_mode_var = tk.StringVar(value="关键字搜索 (类型/描述)")
        self.search_mode_combo = ttk.Combobox(self.frame, textvariable=self.search_mode_var,
                                              values=["关键字搜索 (类型/描述)", "ID搜索"],
                                              state="readonly", width=20)
        self.search_mode_combo.pack(side=tk.LEFT, padx=(0, 5))

        # 搜索输入框
        self.search_entry = ttk.Entry(self.frame, width=15)
        self.search_entry.pack(side=tk.LEFT, padx=(0, 5))

        search_btn = ttk.Button(self.frame, text="Search Errors", command=lambda: search_callback(self.search_mode_var.get()))
        search_btn.pack(side=tk.LEFT)

        clear_btn = ttk.Button(self.frame, text="Clear", command=clear_callback)
        clear_btn.pack(side=tk.LEFT, padx=5)

    def get_search_keyword(self):
        return self.search_entry.get().strip()

    def show_search_results(self, errors):
        dialog = Toplevel()
        dialog.title("Search Results")
        dialog.geometry("500x400")

        result_text = Text(dialog, wrap=tk.WORD, height=20, font=('Helvetica', 10))
        scrollbar = Scrollbar(dialog, orient="vertical", command=result_text.yview)
        result_text.configure(yscrollcommand=scrollbar.set)
        result_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        result_text.insert(tk.END, f"Found {len(errors)} matching errors:\n\n")
        for error_id, error_type, error_desc, position in errors:
            position_str = f"({position[0]},{position[1]})" if isinstance(position, tuple) else position
            result_text.insert(tk.END, f"ID: {error_id}\nType: {error_type}\nDescription: {error_desc}\nPosition: {position_str}\n{'-'*30}\n\n")

        result_text.config(state="disabled")