# error_input.py
import tkinter as tk
from tkinter import ttk

class ErrorInput:
    def __init__(self, parent, main_app):
        self.main_app = main_app
        self.frame = ttk.Frame(parent, width=300, relief="raised", padding=10)
        self.frame.pack_propagate(False)

        # 错误列表
        ttk.Label(self.frame, text="错误列表:").pack(pady=5, anchor=tk.W)
        self.error_listbox = tk.Listbox(self.frame, height=10, font=('Helvetica', 10))
        self.error_listbox.pack(fill=tk.X, pady=5)
        self.error_listbox.bind('<<ListboxSelect>>', lambda e: self.main_app.select_error(self.error_listbox.curselection()[0] if self.error_listbox.curselection() else None))

        # 输入区
        ttk.Label(self.frame, text="错误位置:").pack(pady=5, anchor=tk.W)
        self.error_pos_entry = ttk.Entry(self.frame)
        self.error_pos_entry.pack(fill=tk.X, pady=5)

        ttk.Label(self.frame, text="错误类型:").pack(pady=5, anchor=tk.W)
        self.error_type_entry = ttk.Entry(self.frame)
        self.error_type_entry.pack(fill=tk.X, pady=5)

        ttk.Label(self.frame, text="错误描述:").pack(pady=5, anchor=tk.W)
        self.error_desc_entry = ttk.Entry(self.frame)
        self.error_desc_entry.pack(fill=tk.X, pady=5)

        # 底部按钮组：使用grid布局，支持自动换行
        button_frame = ttk.Frame(self.frame)
        button_frame.pack(pady=10, fill=tk.X)

        # 定义按钮列表：(文本, 命令)
        buttons = [
            ("查看", self.main_app.view_error),
            ("前条", self.main_app.prev_error),
            ("后条", self.main_app.next_error),
            ("修改", lambda: self.main_app.save_error(is_modify=True)),
            ("保存", self.main_app.save_error),
            ("删除", self.main_app.delete_error)
        ]

        # 使用grid布局，每行最多3个按钮，自动换行
        row = 0
        col = 0
        for text, cmd in buttons:
            btn = ttk.Button(button_frame, text=text, command=cmd)
            btn.grid(row=row, column=col, padx=2, pady=2, sticky='ew')  # sticky='ew' 让按钮拉伸填充列宽
            col += 1
            if col > 2:  # 每3个按钮换行
                col = 0
                row += 1

        # 配置列权重，让按钮均匀分布
        for c in range(3):
            button_frame.columnconfigure(c, weight=1)

    def update_error_list(self, errors):
        self.error_listbox.delete(0, tk.END)
        for error in errors:
            self.error_listbox.insert(tk.END, f"ID: {error[0]} - Type: {error[1]}")

    def set_position(self, position):
        self.error_pos_entry.delete(0, tk.END)
        position_str = f"({position[0]},{position[1]})" if isinstance(position, tuple) else position
        self.error_pos_entry.insert(0, position_str)

    def get_position(self):
        pos_str = self.error_pos_entry.get()
        if pos_str.startswith("(") and pos_str.endswith(")"):
            try:
                x, y = map(float, pos_str[1:-1].split(","))
                return (x, y)
            except:
                pass
        # 处理列表格式的字符串，如 "[117.0, 46.0]"
        elif pos_str.startswith("[") and pos_str.endswith("]"):
            try:
                x, y = map(float, pos_str[1:-1].split(","))
                return (x, y)
            except:
                pass
        return pos_str

    def set_type(self, error_type):
        self.error_type_entry.delete(0, tk.END)
        self.error_type_entry.insert(0, error_type)

    def set_desc(self, error_desc):
        self.error_desc_entry.delete(0, tk.END)
        self.error_desc_entry.insert(0, error_desc)

    def get_error_info(self):
        return self.error_type_entry.get(), self.error_desc_entry.get()

    def clear_entries(self):
        self.error_pos_entry.delete(0, tk.END)
        self.error_type_entry.delete(0, tk.END)
        self.error_desc_entry.delete(0, tk.END)