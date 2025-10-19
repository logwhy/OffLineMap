# login.py
import tkinter as tk
from tkinter import ttk, messagebox
import requests
import hashlib

SERVER_URL = 'http://192.168.3.65:5000'  # 修改为实际服务器URL

class LoginWindow:
    def __init__(self, on_login_success):
        self.root = tk.Tk()
        self.root.title("Login")
        self.root.geometry("300x250")
        self.on_login_success = on_login_success

        # 创建主框架并居中放置
        main_frame = ttk.Frame(self.root)
        main_frame.pack(expand=True, fill='both')

        # 创建内容框架并居中
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(expand=True)

        # 在内容框架中添加组件
        ttk.Label(content_frame, text="Username:").pack(pady=5)
        self.username_entry = ttk.Entry(content_frame)
        self.username_entry.pack(pady=5)

        ttk.Label(content_frame, text="Password:").pack(pady=5)
        self.password_entry = ttk.Entry(content_frame, show="*")
        self.password_entry.pack(pady=5)

        ttk.Button(content_frame, text="Login", command=self.login).pack(pady=10)
        ttk.Button(content_frame, text="Register", command=self.register).pack(pady=5)

        self.root.mainloop()

    # login.py
    def login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        try:
            response = requests.post(f"{SERVER_URL}/login", json={'username': username, 'password': password})
            if response.status_code == 200:
                user_id = response.json()['user_id']
                self.root.destroy()
                self.on_login_success(user_id)
            else:
                error_msg = response.json().get('error', 'Server error')
                messagebox.showerror("Error", error_msg)  # 显示具体错误
        except Exception as e:
            messagebox.showerror("Error", f"Server error: {str(e)}")

    def register(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        try:
            response = requests.post(f"{SERVER_URL}/register", json={'username': username, 'password': password})
            if response.status_code == 201:
                messagebox.showinfo("Success", "User registered")
            else:
                messagebox.showerror("Error", response.json()['error'])
        except Exception as e:
            messagebox.showerror("Error", f"Server error: {str(e)}")
